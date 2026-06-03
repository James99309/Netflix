import os
from flask import Flask
from flask_cors import CORS
from config import Config
from app.extensions import db, jwt


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    CORS(app)
    db.init_app(app)
    jwt.init_app(app)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    from app.routes import register_blueprints
    register_blueprints(app)

    from app.cli import register_cli
    register_cli(app)

    # Auto-migrate: add new columns if missing (skip on fresh database)
    with app.app_context():
        _auto_migrate()

    # G-027 (2026-05-19): 健康度调度 (文件锁限制 single-instance, 多 worker 时只一个跑)
    _maybe_start_scheduler(app)

    # S3-2 (位置中台 Spec A): 1Hz position_broadcaster daemon.
    # ensure_started 幂等 (线程 alive → no-op), Flask reloader 多次 create_app 不双起。
    from app.positioning.broadcaster.position_broadcaster import get_position_broadcaster
    get_position_broadcaster().ensure_started(app)

    return app


def _auto_migrate():
    """Add new columns/tables if missing. Extracted from original app.py lines 436-493."""
    from sqlalchemy import inspect, text
    from app.models import (
        ProductType, DeviceBinding, DeviceParamValue,
        PatrolCheckpoint, PatrolRoute,
        PatrolRoutePoint, PatrolPlan, PatrolTask, PatrolCheckin, PatrolException,
        AlarmCode, Alarm,
        WorkUnit, Project, System, Department,
        LoginLog, OperationLog, CommLog, CachedRejectedAttempt,
    )

    insp = inspect(db.engine)
    if not insp.has_table('areas'):
        # Fresh database — skip auto-migration, use `flask init-db` instead
        return

    # Foundation (multi-tenant): work_units → projects → systems/departments
    if not insp.has_table('work_units'):
        WorkUnit.__table__.create(db.engine)
    if not insp.has_table('projects'):
        Project.__table__.create(db.engine)
    if not insp.has_table('systems'):
        System.__table__.create(db.engine)
    if not insp.has_table('departments'):
        Department.__table__.create(db.engine)

    # Partial unique index on systems.code (skip empty codes, soft-delete aware)
    insp = inspect(db.engine)
    sys_indexes = [i['name'] for i in insp.get_indexes('systems')]
    if 'uq_systems_code_active' not in sys_indexes:
        db.session.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_systems_code_active "
            "ON systems (code) WHERE deleted_at IS NULL AND code <> ''"
        ))
        db.session.commit()

    # Partial unique index on projects.code (soft-delete aware)
    proj_indexes = [i['name'] for i in inspect(db.engine).get_indexes('projects')]
    if 'uq_projects_code_active' not in proj_indexes:
        db.session.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_projects_code_active "
            "ON projects (code) WHERE deleted_at IS NULL"
        ))
        db.session.commit()

    # Audit tables for user module
    if not insp.has_table('user_login_logs'):
        LoginLog.__table__.create(db.engine)
    if not insp.has_table('operation_logs'):
        OperationLog.__table__.create(db.engine)

    # Area: add boundary_polygon if missing
    if insp.has_table('areas'):
        cols = [c['name'] for c in insp.get_columns('areas')]
        if 'boundary_polygon' not in cols:
            db.session.execute(text('ALTER TABLE areas ADD COLUMN boundary_polygon JSON'))
            db.session.commit()
        if 'scale' not in cols:
            db.session.execute(text('ALTER TABLE areas ADD COLUMN scale FLOAT'))
            db.session.commit()

    # RTP 定位分布 (2026-05-29): area presence snapshots
    if not insp.has_table('area_presence_snapshots'):
        from app.models.area_presence_snapshot import AreaPresenceSnapshot
        AreaPresenceSnapshot.__table__.create(db.engine)

    # ProductType: create table if missing
    if not insp.has_table('product_types'):
        ProductType.__table__.create(db.engine)

    # Device: rename legacy-aligned columns, then add product_type_id + legacy-compatible columns if missing
    if insp.has_table('devices'):
        cols = [c['name'] for c in insp.get_columns('devices')]

        # Legacy-alignment renames (idempotent). See docs/migration/netflex30-devices.md.
        # Python attribute names now match DB column names = old NetFlex30 schema.
        for old_col, new_col in [
            ('icon', 'device_image'),
            ('location_desc', 'location'),
            ('product_type_id', 'device_type_id'),
        ]:
            if old_col in cols and new_col not in cols:
                db.session.execute(text(f'ALTER TABLE devices RENAME COLUMN {old_col} TO {new_col}'))
        db.session.commit()
        cols = [c['name'] for c in inspect(db.engine).get_columns('devices')]

        # Back-compat: if some very old DB still lacks device_type_id entirely (old name was product_type_id — handled above;
        # this branch covers the even-older case where neither column exists yet).
        if 'device_type_id' not in cols:
            db.session.execute(text(
                'ALTER TABLE devices ADD COLUMN device_type_id INTEGER REFERENCES product_types(id) ON DELETE SET NULL'
            ))
            db.session.commit()
            cols = [c['name'] for c in inspect(db.engine).get_columns('devices')]

        # Legacy-compatible fields from old NetFlex30 devices table
        for col_name, col_sql in [
            ('parent_id', 'INTEGER REFERENCES devices(id) ON DELETE SET NULL'),
            ('sn', 'VARCHAR(255)'),
            ('device_code', 'VARCHAR(255)'),
            ('device_ip', 'VARCHAR(255)'),
            ('device_port', 'INTEGER'),
            ('device_channel_id', 'VARCHAR(255)'),
            ('address', 'VARCHAR(255)'),
            ('location_index', 'VARCHAR(255)'),
            ('location_image', 'VARCHAR(255)'),
            ('is_online', 'BOOLEAN DEFAULT FALSE'),
            ('active_time', 'BIGINT'),
            ('remark', 'VARCHAR(255)'),
            ('tag', 'VARCHAR(255)'),
            ('sort_order', 'INTEGER DEFAULT 50'),
            ('project_id', 'INTEGER REFERENCES projects(id) ON DELETE SET NULL'),
            ('system_id', 'INTEGER REFERENCES systems(id) ON DELETE SET NULL'),
            ('zone_id', 'INTEGER'),
            ('alarm_type_config', 'JSON'),
            ('cabinet_no', 'VARCHAR(128)'),
            ('cabinet_sub_no', 'VARCHAR(128)'),
            ('cradle_charger_type', 'INTEGER'),
            ('talkie_id', 'INTEGER'),
            ('repeater_id', 'INTEGER'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE devices ADD COLUMN {col_name} {col_sql}'))
        db.session.commit()

        # Sprint H.5 / H.7: (project_id, device_ip) 唯一约束
        # H.7: partial index (WHERE deleted_at IS NULL), 允许删除后复用相同 IP
        try:
            db.session.execute(text("ALTER TABLE devices DROP CONSTRAINT IF EXISTS uq_proj_ip"))
            db.session.commit()
        except Exception:
            db.session.rollback()
        try:
            db.session.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_proj_ip ON devices(project_id, device_ip) "
                "WHERE deleted_at IS NULL AND device_ip IS NOT NULL"
            ))
            db.session.commit()
            print('[migrate] devices uq_proj_ip partial index (soft-delete aware)')
        except Exception:
            db.session.rollback()

        # Sprint H.7+: ble_uuid 列 + 项目内别名 partial unique index
        try:
            db.session.execute(text(
                "ALTER TABLE devices ADD COLUMN IF NOT EXISTS ble_uuid VARCHAR(36)"
            ))
            db.session.commit()
            print('[migrate] devices.ble_uuid added')
        except Exception:
            db.session.rollback()
        try:
            db.session.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_proj_alias ON devices(project_id, name) "
                "WHERE deleted_at IS NULL"
            ))
            db.session.commit()
            print('[migrate] devices uq_proj_alias partial index')
        except Exception:
            db.session.rollback()

        # H.7+: device_op_logs 表 (设备白名单操作记录)
        try:
            db.session.execute(text('CREATE TABLE IF NOT EXISTS device_op_logs (id SERIAL PRIMARY KEY, project_id INT, device_id INT, device_alias VARCHAR(100), device_ip VARCHAR(64), action VARCHAR(20) NOT NULL, result VARCHAR(20) NOT NULL, detail TEXT, operator VARCHAR(64), created_at TIMESTAMP DEFAULT now())'))
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_dolog_proj_created ON device_op_logs(project_id, created_at DESC)'))
            db.session.commit()
            print('[migrate] device_op_logs table ready')
        except Exception:
            db.session.rollback()

        # Sprint F2 (2026-05-21): 信道机降级事件接收表
        try:
            db.session.execute(text('''
                CREATE TABLE IF NOT EXISTS channel_machine_health_events (
                    id SERIAL PRIMARY KEY,
                    driver_name VARCHAR(64) NOT NULL,
                    channel_machine_sn VARCHAR(64),
                    state VARCHAR(16) NOT NULL,
                    sample_total INT,
                    sample_zero_speaker INT,
                    detected_at TIMESTAMP,
                    received_at TIMESTAMP NOT NULL DEFAULT now()
                )
            '''))
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_cmhe_driver_name ON channel_machine_health_events(driver_name)'))
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_cmhe_sn ON channel_machine_health_events(channel_machine_sn)'))
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_cmhe_received_at ON channel_machine_health_events(received_at DESC)'))
            db.session.commit()
            print('[migrate] channel_machine_health_events table ready (Sprint F2)')
        except Exception:
            db.session.rollback()

        # Sprint 2.3 Q123: 删 test转正1 测试数据 + product_types 去重 + partial unique index
        try:
            # Q1: 软删 test转正1 (id=10840) — 用户单判 测试数据清掉
            db.session.execute(text(
                "UPDATE devices SET deleted_at = now() "
                "WHERE id = 10840 AND name = 'test转正1' AND deleted_at IS NULL"
            ))
            # Q3: product_types 去重 — 同 (product_type, model, name, brand) 保留 min(id), 其他指向它
            db.session.execute(text('''
                WITH grp AS (
                    SELECT id, MIN(id) OVER (PARTITION BY product_type, model, name, brand) AS keeper
                    FROM product_types WHERE deleted_at IS NULL
                )
                UPDATE devices SET device_type_id = g.keeper
                FROM grp g WHERE devices.device_type_id = g.id AND g.id != g.keeper
            '''))
            # 再软删 dup
            db.session.execute(text('''
                WITH grp AS (
                    SELECT id, MIN(id) OVER (PARTITION BY product_type, model, name, brand) AS keeper
                    FROM product_types WHERE deleted_at IS NULL
                )
                UPDATE product_types SET deleted_at = now()
                FROM grp g WHERE product_types.id = g.id AND g.id != g.keeper
            '''))
            # partial unique index: 防再写 dup
            db.session.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_product_types_active "
                "ON product_types (product_type, COALESCE(model, ''), name, COALESCE(brand, '')) "
                "WHERE deleted_at IS NULL"
            ))
            db.session.commit()
            print('[migrate] Sprint 2.3 Q123: test转正1 软删 + product_types 去重 + partial unique index ready')
        except Exception as e:
            db.session.rollback()
            print(f'[migrate] Sprint 2.3 Q123 skipped: {e}')

        # Sprint 2.5: building_markers schema 改造 — outdoor 支持
        try:
            from sqlalchemy import inspect as _inspect
            _insp = _inspect(db.engine)
            _bm_cols = [c['name'] for c in _insp.get_columns('building_markers')]
            if 'location_mode' not in _bm_cols:
                db.session.execute(text("ALTER TABLE building_markers ADD COLUMN location_mode VARCHAR(10) DEFAULT 'indoor'"))
            if 'project_id' not in _bm_cols:
                db.session.execute(text("ALTER TABLE building_markers ADD COLUMN project_id INTEGER"))
            if 'outdoor_pos_lng' not in _bm_cols:
                db.session.execute(text("ALTER TABLE building_markers ADD COLUMN outdoor_pos_lng DOUBLE PRECISION"))
            if 'outdoor_pos_lat' not in _bm_cols:
                db.session.execute(text("ALTER TABLE building_markers ADD COLUMN outdoor_pos_lat DOUBLE PRECISION"))
            # NOT NULL → NULL (outdoor 不需要 floor/indoor_pos)
            db.session.execute(text("ALTER TABLE building_markers ALTER COLUMN floor_id DROP NOT NULL"))
            db.session.execute(text("ALTER TABLE building_markers ALTER COLUMN indoor_pos_x DROP NOT NULL"))
            db.session.execute(text("ALTER TABLE building_markers ALTER COLUMN indoor_pos_y DROP NOT NULL"))
            # 老数据 location_mode 设 indoor (默认值已 'indoor', 但显式确保)
            db.session.execute(text("UPDATE building_markers SET location_mode='indoor' WHERE location_mode IS NULL"))
            # 项目 id 反推 (从 floor → area → project)
            db.session.execute(text('''
                UPDATE building_markers bm SET project_id = a.project_id
                FROM floors f JOIN areas a ON a.id = f.area_id
                WHERE bm.floor_id = f.id AND bm.project_id IS NULL
            '''))
            db.session.commit()
            print('[migrate] Sprint 2.5: building_markers schema 改造 (location_mode + project_id + outdoor_pos)')
        except Exception as e:
            db.session.rollback()
            print(f'[migrate] Sprint 2.5 building_markers skipped: {e}')

        # Sprint 2.4: devices.location_mode 列 + 派生
        try:
            from sqlalchemy import inspect as _inspect
            _insp = _inspect(db.engine)
            _cols = [c['name'] for c in _insp.get_columns('devices')]
            if 'location_mode' not in _cols:
                db.session.execute(text("ALTER TABLE devices ADD COLUMN location_mode VARCHAR(10)"))
                db.session.commit()
                print('[migrate] Sprint 2.4: devices.location_mode 列加')
            # 派生 mode (按 floor_id/position_lng/lat 派生 + 冲突 floor_id 优先 + 全空默认 indoor)
            r1 = db.session.execute(text(
                "UPDATE devices SET location_mode = 'indoor' "
                "WHERE location_mode IS NULL AND floor_id IS NOT NULL"
            ))
            r2 = db.session.execute(text(
                "UPDATE devices SET location_mode = 'outdoor' "
                "WHERE location_mode IS NULL AND floor_id IS NULL AND position_lng IS NOT NULL"
            ))
            r3 = db.session.execute(text(
                "UPDATE devices SET location_mode = 'indoor' "
                "WHERE location_mode IS NULL"
            ))
            # 冲突清理: location_mode='indoor' 但 GPS 有值 → 清 GPS (决策 1: floor_id 优先)
            r4 = db.session.execute(text(
                "UPDATE devices SET position_lng = NULL, position_lat = NULL "
                "WHERE location_mode = 'indoor' AND position_lng IS NOT NULL"
            ))
            db.session.commit()
            print(f'[migrate] Sprint 2.4: location_mode 派生 indoor={r1.rowcount} outdoor={r2.rowcount} default_indoor={r3.rowcount} 清冲突 GPS={r4.rowcount}')
        except Exception as e:
            db.session.rollback()
            print(f'[migrate] Sprint 2.4 location_mode skipped: {e}')

        # Sprint 2.3 hotfix: device_op_logs.operator 历史回填 user:{id} → realname/account
        try:
            r = db.session.execute(text(
                "UPDATE device_op_logs dol "
                "SET operator = COALESCE(NULLIF(u.realname, ''), u.account) "
                "FROM users u "
                "WHERE dol.operator ~ '^user:[0-9]+$' "
                "AND CAST(SUBSTRING(dol.operator FROM 6) AS INTEGER) = u.id"
            ))
            db.session.commit()
            print(f'[migrate] Sprint 2.3 hotfix: device_op_logs operator backfill done (rows: {r.rowcount})')
        except Exception as e:
            db.session.rollback()
            print(f'[migrate] Sprint 2.3 hotfix operator skipped: {e}')

        # Sprint 2.3: 设备 area_id 回填 + location <- remark 迁移
        try:
            r1 = db.session.execute(text(
                'UPDATE devices SET area_id = f.area_id '
                'FROM floors f WHERE devices.floor_id = f.id '
                'AND devices.area_id IS NULL AND devices.floor_id IS NOT NULL '
                'AND devices.deleted_at IS NULL'
            ))
            db.session.execute(text(
                "UPDATE devices SET location = remark "
                "WHERE remark IS NOT NULL AND remark != '' "
                "AND (location IS NULL OR location = '') "
                "AND deleted_at IS NULL"
            ))
            db.session.commit()
            print(f'[migrate] Sprint 2.3: device.area_id backfill + location<-remark done (area_id rows: {r1.rowcount})')
        except Exception as e:
            db.session.rollback()
            print(f'[migrate] Sprint 2.3 skipped: {e}')


        # Partial unique index on device_code (soft-delete aware, skip NULLs)
        insp = inspect(db.engine)
        dev_indexes = [i['name'] for i in insp.get_indexes('devices')]
        if 'uq_devices_code_active' not in dev_indexes:
            db.session.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS uq_devices_code_active '
                'ON devices (device_code) WHERE deleted_at IS NULL AND device_code IS NOT NULL'
            ))
            db.session.commit()

    # Personnel: add new columns if missing
    if insp.has_table('personnel'):
        cols = [c['name'] for c in insp.get_columns('personnel')]
        for col_name, col_sql in [
            ('phone', 'VARCHAR(20)'),
            ('gender', 'VARCHAR(10)'),
            ('age', 'INTEGER'),
            ('employee_id', 'VARCHAR(50)'),
            ('bound_device_id', 'INTEGER REFERENCES devices(id) ON DELETE SET NULL'),
            ('nickname', 'VARCHAR(50)'),
            ('avatar', 'VARCHAR(255)'),
            ('email', 'VARCHAR(100)'),
            ('birthday', 'DATE'),
            ("role", "VARCHAR(20) DEFAULT 'engineer'"),
            ("status", "VARCHAR(20) DEFAULT 'active'"),
            ('remark', 'TEXT'),
            ('last_active_at', 'TIMESTAMP'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE personnel ADD COLUMN {col_name} {col_sql}'))
        db.session.commit()

    # Create patrol tables if missing
    if not insp.has_table('device_bindings'):
        DeviceBinding.__table__.create(db.engine)
    if not insp.has_table('device_param_values'):
        DeviceParamValue.__table__.create(db.engine)
    if not insp.has_table('comm_logs'):
        CommLog.__table__.create(db.engine)

    # G-016: comm_logs 加 client_id (边缘生成的幂等键)
    if insp.has_table('comm_logs'):
        cols = [c['name'] for c in insp.get_columns('comm_logs')]
        if 'client_id' not in cols:
            db.session.execute(text('ALTER TABLE comm_logs ADD COLUMN client_id VARCHAR(32)'))
            db.session.execute(text(
                'CREATE INDEX IF NOT EXISTS ix_comm_logs_client_id ON comm_logs(client_id)'
            ))
            db.session.commit()

        # G-022: 加 effective_version_id (该日志产生时网关 active 的驱动版本)
        if 'effective_version_id' not in cols:
            db.session.execute(text(
                'ALTER TABLE comm_logs ADD COLUMN effective_version_id INTEGER'
            ))
            db.session.execute(text(
                'CREATE INDEX IF NOT EXISTS ix_comm_logs_eff_version_id '
                'ON comm_logs(effective_version_id) WHERE effective_version_id IS NOT NULL'
            ))
            db.session.commit()
            print('[migrate] G-022: comm_logs.effective_version_id added')

    # G-016 P2: comm_logs 24h retention - TimescaleDB add_job
    # (timescaledb 已安装; comm_logs 不是 hypertable, 用普通 DELETE)
    try:
        db.session.execute(text("""
            CREATE OR REPLACE PROCEDURE comm_logs_retention(job_id INT, config JSONB)
            LANGUAGE plpgsql AS $proc$
            BEGIN
                DELETE FROM comm_logs WHERE ts < NOW() - INTERVAL '24 hours';
            END$proc$;
        """))
        db.session.commit()
        existing = db.session.execute(text(
            "SELECT job_id FROM timescaledb_information.jobs WHERE proc_name = 'comm_logs_retention'"
        )).first()
        if not existing:
            db.session.execute(text("SELECT add_job('comm_logs_retention', INTERVAL '1 hour')"))
            db.session.commit()
            print('[migrate] comm_logs_retention job scheduled (1h interval)')
        else:
            print(f'[migrate] comm_logs_retention job already exists (id={existing[0]})')
    except Exception as _e:
        db.session.rollback()
        print(f'[migrate] comm_logs_retention setup failed: {_e}')

    # G-017: cached_rejected_attempts mirror 表 (陌生设备访问 — 多网关聚合)
    if not insp.has_table('cached_rejected_attempts'):
        CachedRejectedAttempt.__table__.create(db.engine)
        print('[migrate] cached_rejected_attempts table created')

    if not insp.has_table('patrol_checkpoints'):
        PatrolCheckpoint.__table__.create(db.engine)
    if not insp.has_table('patrol_routes'):
        PatrolRoute.__table__.create(db.engine)
    if not insp.has_table('patrol_route_points'):
        PatrolRoutePoint.__table__.create(db.engine)

    # PatrolRoutePoint: add waypoints if missing
    if insp.has_table('patrol_route_points'):
        cols = [c['name'] for c in insp.get_columns('patrol_route_points')]
        if 'waypoints' not in cols:
            db.session.execute(text('ALTER TABLE patrol_route_points ADD COLUMN waypoints JSON'))
            db.session.commit()

    if not insp.has_table('patrol_plans'):
        PatrolPlan.__table__.create(db.engine)
    if not insp.has_table('patrol_tasks'):
        PatrolTask.__table__.create(db.engine)
    if not insp.has_table('patrol_checkins'):
        PatrolCheckin.__table__.create(db.engine)

    # Guard against duplicate plan-driven tasks (ensure_daily_tasks race)
    task_indexes = [i['name'] for i in inspect(db.engine).get_indexes('patrol_tasks')]
    if 'uq_patrol_tasks_plan_date' not in task_indexes:
        db.session.execute(text(
            'CREATE UNIQUE INDEX IF NOT EXISTS uq_patrol_tasks_plan_date '
            'ON patrol_tasks (plan_id, task_date) WHERE plan_id IS NOT NULL'
        ))
        db.session.commit()

    # Patrol alignment (old NetFlex30 → Netflex):
    # see docs/migration/netflex30-patrol.md and docs/plans/2026-04-11-patrol-old-alignment.md
    insp = inspect(db.engine)

    # PatrolPlan: add new columns, then drop legacy personnel_id after last-chance backfill.
    if insp.has_table('patrol_plans'):
        cols = [c['name'] for c in insp.get_columns('patrol_plans')]
        for col_name, col_sql in [
            ('serial_number', 'VARCHAR(32)'),
            ('member_ids', 'JSON'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE patrol_plans ADD COLUMN {col_name} {col_sql}'))
        if 'personnel_id' in cols:
            # Last-chance backfill, then drop the deprecated single-FK column.
            db.session.execute(text('ALTER TABLE patrol_plans ALTER COLUMN personnel_id DROP NOT NULL'))
            db.session.execute(text(
                "UPDATE patrol_plans SET member_ids = json_build_array(personnel_id) "
                "WHERE member_ids IS NULL AND personnel_id IS NOT NULL"
            ))
            db.session.execute(text('ALTER TABLE patrol_plans DROP COLUMN personnel_id'))
        # Status normalization: 'active' → 'running', 'done' → 'completed'
        db.session.execute(text(
            "UPDATE patrol_plans SET status = CASE status "
            "WHEN 'active' THEN 'running' "
            "WHEN 'done' THEN 'completed' "
            "ELSE status END"
        ))
        db.session.commit()

    # PatrolTask: add new columns, then drop legacy personnel_id after last-chance backfill.
    if insp.has_table('patrol_tasks'):
        cols = [c['name'] for c in insp.get_columns('patrol_tasks')]
        for col_name, col_sql in [
            ('serial_number', 'VARCHAR(32)'),
            ('member_ids', 'JSON'),
            ('completion_pct', 'NUMERIC(5,2)'),
            ('execution_time', 'INTEGER'),
            ('started_at', 'TIMESTAMP'),
            ('finished_at', 'TIMESTAMP'),
            ('is_notified', 'BOOLEAN DEFAULT FALSE NOT NULL'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE patrol_tasks ADD COLUMN {col_name} {col_sql}'))
        if 'personnel_id' in cols:
            db.session.execute(text('ALTER TABLE patrol_tasks ALTER COLUMN personnel_id DROP NOT NULL'))
            db.session.execute(text(
                "UPDATE patrol_tasks SET member_ids = json_build_array(personnel_id) "
                "WHERE member_ids IS NULL AND personnel_id IS NOT NULL"
            ))
            db.session.execute(text('ALTER TABLE patrol_tasks DROP COLUMN personnel_id'))
        # Status normalization: 'in_progress' → 'running', 'done' → 'completed'
        db.session.execute(text(
            "UPDATE patrol_tasks SET status = CASE status "
            "WHEN 'in_progress' THEN 'running' "
            "WHEN 'done' THEN 'completed' "
            "ELSE status END"
        ))
        db.session.commit()

    # PatrolException: new table (forward reference for FK from patrol_checkins.exception_id)
    insp = inspect(db.engine)
    if not insp.has_table('patrol_exceptions'):
        PatrolException.__table__.create(db.engine)

    # PatrolCheckin: event_type, is_success, exception_id
    insp = inspect(db.engine)
    if insp.has_table('patrol_checkins'):
        cols = [c['name'] for c in insp.get_columns('patrol_checkins')]
        for col_name, col_sql in [
            ('event_type', "VARCHAR(20) DEFAULT 'checkpoint' NOT NULL"),
            ('is_success', 'BOOLEAN DEFAULT TRUE NOT NULL'),
            ('exception_id', 'INTEGER REFERENCES patrol_exceptions(id) ON DELETE SET NULL'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE patrol_checkins ADD COLUMN {col_name} {col_sql}'))
        db.session.commit()

    # Soft-delete: add deleted_at to entities that need it
    # (areas/floors/product_types 新增:2026-04-16 修孤立 FK 根因——
    #  它们历史上走物理删除,导致 pg_dump 出来子表有孤立行)
    for table_name in ('devices', 'personnel', 'patrol_checkpoints', 'patrol_routes',
                       'patrol_plans', 'areas', 'floors', 'product_types'):
        if insp.has_table(table_name):
            cols = [c['name'] for c in insp.get_columns(table_name)]
            if 'deleted_at' not in cols:
                db.session.execute(text(f'ALTER TABLE {table_name} ADD COLUMN deleted_at TIMESTAMP'))
                db.session.commit()

    # 地图区域重构 (2026-04-24): floors 表增加 PDF 源文件 / 楼层号 / 上下层对齐 字段
    # 注: JSON DEFAULT 不放进 SQL (冒号会被 SQLAlchemy 当 bind 参数), 由 Python 层面处理 NULL
    if insp.has_table('floors'):
        floor_cols = {c['name'] for c in insp.get_columns('floors')}
        for col_name, col_sql in [
            ('source_path',  'VARCHAR(500)'),                # 原始 PDF/PNG 路径
            ('source_type',  'VARCHAR(10)'),                 # 'pdf'/'png'/'jpg'
            ('image_type',   "VARCHAR(10) DEFAULT 'png'"),   # 'svg'/'png' 展示用
            ('floor_num',    'INTEGER'),                     # 1, 2, -1, NULL
            ('align_anchor', 'JSON'),                        # {x, y} 参考点像素
            ('align_offset', 'JSON'),                        # {x, y} 用户微调; NULL = 视为 {0,0}
            ('crop_polygon', 'JSON'),                        # [{x,y},...] 选框, NULL=全图
            ('is_basis',     'BOOLEAN NOT NULL DEFAULT FALSE'),  # 该 area 内基准楼层标记
            ('original_filename', 'VARCHAR(255)'),           # 用户上传的原始文件名
            ('file_size',         'BIGINT'),                 # 原始文件字节数
            ('align_ref_floor_id', 'INTEGER'),                    # 对齐参考楼层 FK (NULL=基准层)
            ('align_offset_abs',   'JSON'),                       # 相对基准层绝对偏移
            ('use_type',           'VARCHAR(50)'),                 # 业态
            ('pivot_anchor',       'JSON'),                        # 第二对齐点(对齐转换层) {x,y}
            # 楼层图纸渲染策略 (2026-05-07): SVG + PNG 双输出 + 瓦片化占坑
            ('preview_path',       'VARCHAR(500)'),                # PNG 预览图路径
            ('image_strategy',     "VARCHAR(10) DEFAULT 'svg'"),   # 'svg'/'png'/'tiles' (tiles 占坑)
            ('svg_size',           'BIGINT'),                      # SVG 字节数 (前端阈值用)
            ('alignment_locked',   'BOOLEAN NOT NULL DEFAULT FALSE'),  # Step 3 用户主动锁定标记
        ]:
            if col_name not in floor_cols:
                db.session.execute(text(f'ALTER TABLE floors ADD COLUMN {col_name} {col_sql}'))
        db.session.commit()

    # Users table
    from app.models.user import User
    if not insp.has_table('users'):
        User.__table__.create(db.engine)
        # Create default admin account
        admin = User(account='admin', realname='系统管理员', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
    elif insp.has_table('users'):
        cols = [c['name'] for c in insp.get_columns('users')]
        if 'deleted_at' not in cols:
            db.session.execute(text('ALTER TABLE users ADD COLUMN deleted_at TIMESTAMP'))
            # Replace unique constraint with partial unique index (only active records)
            db.session.execute(text('ALTER TABLE users DROP CONSTRAINT IF EXISTS users_account_key'))
            db.session.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS uq_users_account_active ON users (account) WHERE deleted_at IS NULL'))
            db.session.commit()
        else:
            # Ensure partial index exists even if deleted_at was already added
            indexes = [i['name'] for i in insp.get_indexes('users')]
            if 'uq_users_account_active' not in indexes:
                db.session.execute(text('ALTER TABLE users DROP CONSTRAINT IF EXISTS users_account_key'))
                db.session.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS uq_users_account_active ON users (account) WHERE deleted_at IS NULL'))
                db.session.commit()

        # Supplement fields imported from old users schema
        cols = [c['name'] for c in insp.get_columns('users')]
        for col_name, col_sql in [
            ('nickname', "VARCHAR(100) DEFAULT ''"),
            ('email', 'VARCHAR(100)'),
            ('avatar', "VARCHAR(255) DEFAULT ''"),
            ('gender', "VARCHAR(10) DEFAULT ''"),
            ('summary', "VARCHAR(255) DEFAULT ''"),
            ('province', "VARCHAR(20) DEFAULT ''"),
            ('city', "VARCHAR(20) DEFAULT ''"),
            ('county', "VARCHAR(20) DEFAULT ''"),
            ('push_enabled', 'BOOLEAN DEFAULT FALSE'),
            ("type", "VARCHAR(20) DEFAULT 'user'"),
            ('work_unit_type', 'INTEGER DEFAULT 0'),
            ('work_unit_id', 'INTEGER'),
            ('is_vip', 'BOOLEAN DEFAULT FALSE'),
            ('vip_mode', "VARCHAR(50) DEFAULT ''"),
            ('is_vip_auto_renew', 'BOOLEAN DEFAULT FALSE'),
            ('vip_auto_renew_mode', 'INTEGER DEFAULT 0'),
            ('vip_overtime', 'TIMESTAMP'),
        ]:
            if col_name not in cols:
                db.session.execute(text(f'ALTER TABLE users ADD COLUMN {col_name} {col_sql}'))
        db.session.commit()

        # Partial unique index on email (soft-delete aware, skip NULLs)
        indexes = [i['name'] for i in insp.get_indexes('users')]
        if 'uq_users_email_active' not in indexes:
            db.session.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_active '
                'ON users (email) WHERE deleted_at IS NULL AND email IS NOT NULL'
            ))
            db.session.commit()

        # Upgrade users.work_unit_id to a real FK (runs after the column is guaranteed to exist)
        insp = inspect(db.engine)
        user_fks = [fk['constrained_columns'] for fk in insp.get_foreign_keys('users')]
        if ['work_unit_id'] not in user_fks:
            db.session.execute(text(
                'ALTER TABLE users ADD CONSTRAINT fk_users_work_unit '
                'FOREIGN KEY (work_unit_id) REFERENCES work_units(id) ON DELETE SET NULL'
            ))
            db.session.commit()

    # Alarm system: alarm_codes / alarms
    if not insp.has_table('alarm_codes'):
        AlarmCode.__table__.create(db.engine)
    if not insp.has_table('alarms'):
        Alarm.__table__.create(db.engine)
    # DDP-S2 (2026-05-27): AlarmRule 旧扁平模型 G-030 已 0 调用, DROP 表
    if insp.has_table('alarm_rules'):
        db.session.execute(text('DROP TABLE IF EXISTS alarm_rules'))
        db.session.commit()
        print('[migrate] DDP-S2: dropped legacy alarm_rules table')

    # Alarm indexes (partial unique + composites). Use IF NOT EXISTS so it's idempotent.
    # v0.6 (2026-05-22): unique 索引谓词改 status='triggered' (新建未处理才 dedup,
    # acknowledged/processing 时重复触发会另立一条)
    db.session.execute(text(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_alarms_active_per_device "
        "ON alarms (device_id, alarm_type) WHERE status = 'triggered'"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS idx_alarms_status_created "
        "ON alarms (status, created_at DESC)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS idx_alarms_device_created "
        "ON alarms (device_id, created_at DESC)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS idx_alarms_system_created "
        "ON alarms (system_id, created_at DESC)"
    ))
    db.session.commit()

    # G-027 (2026-05-19): alarms.driver_version_id 追溯告警出处的驱动版本
    insp = inspect(db.engine)
    alarm_cols = [c['name'] for c in insp.get_columns('alarms')]
    if 'driver_version_id' not in alarm_cols:
        db.session.execute(text(
            'ALTER TABLE alarms ADD COLUMN driver_version_id INTEGER '
            'REFERENCES driver_versions(id) ON DELETE SET NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS ix_alarms_driver_version_id '
            'ON alarms(driver_version_id) WHERE driver_version_id IS NOT NULL'
        ))
        db.session.commit()
        print('[migrate] G-027: alarms.driver_version_id added')

    # 标准化映射 (2026-05-22): alarms.standard_code 跨驱动统计切片用
    if 'standard_code' not in alarm_cols:
        db.session.execute(text(
            'ALTER TABLE alarms ADD COLUMN standard_code VARCHAR(20)'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_alarms_std_code '
            'ON alarms(standard_code) WHERE standard_code IS NOT NULL'
        ))
        db.session.commit()
        print('[migrate] alarms.standard_code added')

    # Work order system
    from app.models.workorder import (
        WorkOrder, WorkOrderAlarmItem, WorkOrderMaintenanceItem, WorkOrderHistory,
    )
    for tbl, cls in [
        ('work_orders', WorkOrder),
        ('work_order_alarm_items', WorkOrderAlarmItem),
        ('work_order_maintenance_items', WorkOrderMaintenanceItem),
        ('work_order_history', WorkOrderHistory),
    ]:
        if not insp.has_table(tbl):
            cls.__table__.create(db.engine)
    db.session.execute(text(
        'CREATE UNIQUE INDEX IF NOT EXISTS uq_work_orders_order_no '
        'ON work_orders (order_no) WHERE deleted_at IS NULL'
    ))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_work_orders_status_type '
        'ON work_orders (status, type, created_at DESC)'
    ))
    db.session.commit()

    # Notification system
    from app.models.notification import Notification
    if not insp.has_table('notifications'):
        Notification.__table__.create(db.engine)
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_notifications_user_unread '
        'ON notifications (user_id, created_at DESC) WHERE read_at IS NULL'
    ))
    db.session.commit()

    # Service accounts (edge gateway etc. machine identities)
    from app.models.service_account import ServiceAccount
    if not insp.has_table('service_accounts'):
        ServiceAccount.__table__.create(db.engine)
        db.session.execute(text(
            'CREATE UNIQUE INDEX IF NOT EXISTS uq_service_accounts_name_active '
            'ON service_accounts (name) WHERE deleted_at IS NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_service_accounts_prefix '
            'ON service_accounts (api_key_prefix) WHERE deleted_at IS NULL'
        ))
        db.session.commit()

    # Recording system
    from app.models.recording import Recording
    if not insp.has_table('recordings'):
        Recording.__table__.create(db.engine)

    # Sprint 0 (2026-05-20) 通话录音模块 schema 演进:
    # 老 file_name 列 DB 保留兼容, 模型层不读写; 新增字段对齐云端为主+网关过渡的存储模型
    insp = inspect(db.engine)
    rec_cols = [c['name'] for c in insp.get_columns('recordings')]
    _rec_adds = []
    if 'device_code' not in rec_cols:
        _rec_adds.append(('device_code', 'VARCHAR(64)'))
    if 'file_path' not in rec_cols:
        _rec_adds.append(('file_path', 'VARCHAR(500)'))
    if 'original_name' not in rec_cols:
        _rec_adds.append(('original_name', 'VARCHAR(255)'))
    if 'mime_type' not in rec_cols:
        _rec_adds.append(('mime_type', 'VARCHAR(32)'))
    if 'gateway_id' not in rec_cols:
        _rec_adds.append(('gateway_id', 'INTEGER'))
    if 'deleted_at' not in rec_cols:
        _rec_adds.append(('deleted_at', 'TIMESTAMP WITHOUT TIME ZONE'))
    # Sprint C (2026-05-21): 驱动协议字段透传到云端
    if 'speaker_talkie_id' not in rec_cols:
        _rec_adds.append(('speaker_talkie_id', 'INTEGER'))
    if 'receiver_talkie_id' not in rec_cols:
        _rec_adds.append(('receiver_talkie_id', 'INTEGER'))
    if 'communication_timeslot' not in rec_cols:
        _rec_adds.append(('communication_timeslot', 'INTEGER'))
    if 'channel_machine_code' not in rec_cols:
        _rec_adds.append(('channel_machine_code', 'VARCHAR(64)'))
    if 'channel_machine_id' not in rec_cols:
        _rec_adds.append(('channel_machine_id', 'INTEGER'))
    # Sprint G (2026-05-21): 通话录音按系统区分, system_id 主链=信道机.system_id
    if 'system_id' not in rec_cols:
        _rec_adds.append(('system_id', 'INTEGER'))
    for col, typ in _rec_adds:
        db.session.execute(text(f'ALTER TABLE recordings ADD COLUMN IF NOT EXISTS {col} {typ}'))
    if _rec_adds:
        db.session.commit()
        print(f'[migrate] Sprint 0/C/F: recordings added cols {[c for c, _ in _rec_adds]}')
    # Sprint C: 给主呼 talkie_id 和信道机 code 加索引 (列表筛选/聚合用)
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_speaker_talkie '
        'ON recordings (speaker_talkie_id) WHERE deleted_at IS NULL'
    ))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_channel_machine '
        'ON recordings (channel_machine_id) WHERE deleted_at IS NULL'
    ))
    # Sprint G: system_id 索引 (列表+5分析API筛选用)
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_system '
        'ON recordings (system_id) WHERE deleted_at IS NULL'
    ))
    db.session.commit()

    # Sprint G (2026-05-21): 历史回填 system_id —— 主链信道机, 兜底主呼对讲机.
    # 幂等: 只回填 system_id IS NULL 的行; 已有值不动. ondelete=SET NULL 时再跑也安全.
    _bf = db.session.execute(text('''
        UPDATE recordings r
        SET system_id = d.system_id
        FROM devices d
        WHERE r.system_id IS NULL
          AND r.deleted_at IS NULL
          AND r.channel_machine_id IS NOT NULL
          AND d.id = r.channel_machine_id
          AND d.system_id IS NOT NULL
    '''))
    _bf2 = db.session.execute(text('''
        UPDATE recordings r
        SET system_id = d.system_id
        FROM devices d
        WHERE r.system_id IS NULL
          AND r.deleted_at IS NULL
          AND r.device_id IS NOT NULL
          AND d.id = r.device_id
          AND d.system_id IS NOT NULL
    '''))
    if (_bf.rowcount or 0) + (_bf2.rowcount or 0) > 0:
        db.session.commit()
        print(f'[migrate] Sprint G: recordings.system_id backfilled '
              f'cm={_bf.rowcount} fallback_dev={_bf2.rowcount}')

    # 老 file_name 列改为 nullable (新行不写它, 等 180d 后单独 DROP)
    fn_col = next((c for c in insp.get_columns('recordings') if c['name'] == 'file_name'), None)
    if fn_col is not None and fn_col.get('nullable') is False:
        db.session.execute(text('ALTER TABLE recordings ALTER COLUMN file_name DROP NOT NULL'))
        db.session.commit()
        print('[migrate] Sprint 0: recordings.file_name DROP NOT NULL')

    # 索引重建为 partial (跳过软删行)
    db.session.execute(text('DROP INDEX IF EXISTS idx_recordings_device_start'))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_project_start '
        'ON recordings (project_id, start_time DESC NULLS LAST) WHERE deleted_at IS NULL'
    ))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_device_start '
        'ON recordings (device_id, start_time DESC NULLS LAST) WHERE deleted_at IS NULL'
    ))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_personnel '
        'ON recordings (personnel_id) WHERE deleted_at IS NULL'
    ))
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_recordings_devcode '
        'ON recordings (device_code) WHERE device_id IS NULL'
    ))
    db.session.commit()

    # Talkie report (对讲机位置/电量上报) — edge gateway push target
    from app.models.talkie_report import TalkieReport
    if not insp.has_table('talkie_reports'):
        TalkieReport.__table__.create(db.engine)
    db.session.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_talkie_reports_device_time '
        'ON talkie_reports (device_id, reported_at DESC)'
    ))
    db.session.commit()

    # Driver registry 三级模型: DriverType -> Driver -> DriverVersion, 加上 DriverTarget 历史槽位
    from app.models.driver import (
        DriverType, Driver, DriverVersion, DriverAlarmCode, DriverParam, DriverTarget,
    )
    for model in (DriverType, Driver, DriverVersion, DriverAlarmCode, DriverParam, DriverTarget):
        if not insp.has_table(model.__tablename__):
            model.__table__.create(db.engine)
    # 旧 uq_drivers_name_version_active 索引由迁移 SQL 在老 drivers 表 rename 时已带走,
    # 新 drivers 表的唯一约束由 migration SQL 创建 (type_id, name)。这里不再 CREATE。
    db.session.commit()

    # G-027 (2026-05-19): driver_alarm_codes.category 列 (admin 按驱动版本独立打)
    insp = inspect(db.engine)
    dac_cols = [c['name'] for c in insp.get_columns('driver_alarm_codes')]
    if 'category' not in dac_cols:
        db.session.execute(text(
            'ALTER TABLE driver_alarm_codes ADD COLUMN category VARCHAR(16)'
        ))
        db.session.commit()
        print('[migrate] G-027: driver_alarm_codes.category added')

    # 标准化映射 (2026-05-22): driver_alarm_codes.standard_code 指向 alarm_codes.code (软引用)
    if 'standard_code' not in dac_cols:
        db.session.execute(text(
            'ALTER TABLE driver_alarm_codes ADD COLUMN standard_code VARCHAR(20)'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_dac_std_code '
            'ON driver_alarm_codes(standard_code) WHERE standard_code IS NOT NULL'
        ))
        db.session.commit()
        print('[migrate] driver_alarm_codes.standard_code added')

    # G-011 配对码: 短码 → 边缘首次接入
    from app.models.pairing_code import PairingCode
    if not insp.has_table(PairingCode.__tablename__):
        PairingCode.__table__.create(db.engine)
    db.session.commit()

    # G-014 网关运行状态阈值 (单例)。
    # 2026-04-20 语义改版: online/slow/long_offline 秒数阈值 → heartbeat 周期数。
    # 若旧表结构存在, 直接 DROP 重建 (单例配置, 老默认值无保留价值)。
    from app.models.gateway_status_config import GatewayStatusConfig
    _tbl = GatewayStatusConfig.__tablename__
    if insp.has_table(_tbl):
        old_cols = {c['name'] for c in insp.get_columns(_tbl)}
        if 'heartbeat_period_sec' not in old_cols:
            db.session.execute(text(f'DROP TABLE {_tbl}'))
            db.session.commit()
            insp = inspect(db.engine)  # 刷新 inspector
    if not insp.has_table(_tbl):
        GatewayStatusConfig.__table__.create(db.engine)
    # 确保有 id=1 这行(单例)
    if not db.session.query(GatewayStatusConfig).filter_by(id=1).first():
        db.session.add(GatewayStatusConfig(id=1))
    db.session.commit()

    # 阶段 5: users 表加 must_change_password / password_changed_at
    # (必须在 RBAC bootstrap 之前, 因为 bootstrap_rbac 会 SELECT users.*)
    user_cols = [c['name'] for c in inspect(db.engine).get_columns('users')]
    if 'must_change_password' not in user_cols:
        db.session.execute(text(
            'ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE'
        ))
        db.session.commit()
    if 'password_changed_at' not in user_cols:
        db.session.execute(text(
            'ALTER TABLE users ADD COLUMN password_changed_at TIMESTAMP NULL'
        ))
        db.session.commit()

    # 阶段 1: RBAC 底盘 (roles / permissions / role_permissions / user_roles)
    from app.models.role import Role, Permission, RolePermission, UserRole
    for model in (Role, Permission, RolePermission, UserRole):
        if not insp.has_table(model.__tablename__):
            model.__table__.create(db.engine)
    db.session.commit()
    # seed + 迁移
    from app.utils.rbac_bootstrap import bootstrap_rbac
    bootstrap_rbac(db.session)

    # 阶段 3: service_accounts.system_id 字段 + 兜底系统迁移
    sa_cols = [c['name'] for c in inspect(db.engine).get_columns('service_accounts')]
    if 'system_id' not in sa_cols:
        db.session.execute(text(
            'ALTER TABLE service_accounts ADD COLUMN system_id INTEGER '
            'REFERENCES systems(id) ON DELETE SET NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS ix_service_accounts_system_id '
            'ON service_accounts (system_id)'
        ))
        db.session.commit()
    # 迁移: 把所有 role=edge_gateway AND system_id IS NULL 的网关挂到一个默认系统
    from app.models.service_account import ServiceAccount
    from app.models.org import Project, System
    orphan_cnt = db.session.query(ServiceAccount).filter(
        ServiceAccount.role == 'edge_gateway',
        ServiceAccount.system_id.is_(None),
        ServiceAccount.deleted_at.is_(None),
    ).count()
    if orphan_cnt:
        # 找到第一个可用项目作为兜底
        proj = db.session.query(Project).filter(Project.deleted_at.is_(None)) \
            .order_by(Project.id.asc()).first()
        if proj:
            default_sys = db.session.query(System).filter(
                System.project_id == proj.id,
                System.code == 'default',
                System.deleted_at.is_(None),
            ).first()
            if not default_sys:
                default_sys = System(
                    project_id=proj.id, name='默认系统', code='default',
                    sort_order=1, status=1,
                )
                db.session.add(default_sys)
                db.session.flush()
            db.session.query(ServiceAccount).filter(
                ServiceAccount.role == 'edge_gateway',
                ServiceAccount.system_id.is_(None),
                ServiceAccount.deleted_at.is_(None),
            ).update({'system_id': default_sys.id})
            db.session.commit()

    # 阶段(告警规则模板化 - V2): 按型号分层, 系统一对一引用/克隆
    # 旧扁平版表 (alarm_rule_templates + alarm_rule_bindings, 上一轮设计错) 直接 DROP 重建。
    # 老 alarm_rules 表 DDP-S2 (2026-05-27) 已 DROP, G-030 0 调用确认.
    insp = inspect(db.engine)
    # 先 DROP 绑定表 (依赖 templates FK)
    if insp.has_table('alarm_rule_bindings'):
        db.session.execute(text('DROP TABLE IF EXISTS alarm_rule_bindings CASCADE'))
        db.session.commit()
        insp = inspect(db.engine)
    # 检查模板表是旧 schema 还是新 schema: 老表有 device_type 列, 新表没有
    if insp.has_table('alarm_rule_templates'):
        cols = {c['name'] for c in insp.get_columns('alarm_rule_templates')}
        if 'device_type' in cols and 'owner_system_id' not in cols:
            # 老 schema, DROP 重建
            db.session.execute(text('DROP TABLE IF EXISTS alarm_rule_templates CASCADE'))
            db.session.commit()
            insp = inspect(db.engine)

    from app.models.alarm import AlarmRuleTemplate, AlarmRuleTemplateItem
    if not insp.has_table(AlarmRuleTemplate.__tablename__):
        AlarmRuleTemplate.__table__.create(db.engine)
    if not insp.has_table(AlarmRuleTemplateItem.__tablename__):
        AlarmRuleTemplateItem.__table__.create(db.engine)
    db.session.commit()

    # systems 加 alarm_template_id 列 (幂等)
    sys_cols = [c['name'] for c in inspect(db.engine).get_columns('systems')]
    if 'alarm_template_id' not in sys_cols:
        db.session.execute(text(
            'ALTER TABLE systems ADD COLUMN alarm_template_id INTEGER '
            'REFERENCES alarm_rule_templates(id) ON DELETE SET NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS ix_systems_alarm_template_id ON systems (alarm_template_id)'
        ))
        db.session.commit()

    # 种一个空的"默认模板" (is_system=true, 不可删), 用户从这里克隆或直接编辑
    if db.session.query(AlarmRuleTemplate).count() == 0:
        db.session.add(AlarmRuleTemplate(
            code='default',
            name='默认告警规则模板',
            description='内置模板, 作为新模板克隆的起点; 可以直接编辑 items 或克隆定制。',
            is_system=True,
            owner_system_id=None,
        ))
        db.session.commit()

    # ── 阶段(项目信息重构 2026-04-23): 本地单项目模型 ──────────────
    # A. Project 新增 description / construction_unit_id
    insp = inspect(db.engine)
    proj_cols = [c['name'] for c in insp.get_columns('projects')]
    # Sprint -1: projects.timezone for overview module (timezone refactor 2026-05-10)
    if 'timezone' not in proj_cols:
        db.session.execute(text(
            "ALTER TABLE projects ADD COLUMN timezone VARCHAR(64) DEFAULT 'Asia/Shanghai'"
        ))
        db.session.commit()


    # ============================================================
    # Sprint 0 (overview module data-model retrofit, 2026-05-11):
    #   - devices.is_cross_system + cross_system_ids (cross-band combiner)
    #   - product_types.sub_type + supported_bands (combiner same/cross-band)
    #   - data backfill: single-gateway project -> devices.gateway_id
    #   - data backfill: combiner sub_type auto-tag by name pattern
    # NOTE: devices.gateway_id (no FK, added in earlier sprint) is reused as
    # the service_account_id reference per plan v1.0 sec.18 naming note.
    # ============================================================
    dev_cols_s0 = [c["name"] for c in inspect(db.engine).get_columns("devices")]
    if "is_cross_system" not in dev_cols_s0:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN is_cross_system BOOLEAN NOT NULL DEFAULT FALSE"
        ))
        db.session.commit()
    if "cross_system_ids" not in dev_cols_s0:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN cross_system_ids JSONB DEFAULT '[]'::jsonb"
        ))
        db.session.commit()

    pt_cols_s0 = [c["name"] for c in inspect(db.engine).get_columns("product_types")]
    if "sub_type" not in pt_cols_s0:
        db.session.execute(text(
            "ALTER TABLE product_types ADD COLUMN sub_type VARCHAR(32)"
        ))
        db.session.commit()
    if "supported_bands" not in pt_cols_s0:
        db.session.execute(text(
            "ALTER TABLE product_types ADD COLUMN supported_bands JSONB DEFAULT '[]'::jsonb"
        ))
        db.session.commit()

    # Backfill 1: combiner sub_type auto-tag
    # - "定向耦合合路器" -> same_band (single freq band per model)
    # - "系统合路器"     -> cross_band (multi-band terminal merge)
    # - 双工器           -> duplexer (kept distinct from combiner)
    _r1 = db.session.execute(text(
        "UPDATE product_types SET sub_type='same_band' "
        "WHERE product_type='合路器' AND name LIKE '定向耦合%' "
        "AND sub_type IS NULL AND deleted_at IS NULL"
    )).rowcount
    _r2 = db.session.execute(text(
        "UPDATE product_types SET sub_type='cross_band' "
        "WHERE product_type='合路器' AND name LIKE '系统合路器%' "
        "AND sub_type IS NULL AND deleted_at IS NULL"
    )).rowcount
    # NOTE: duplexer (双工器) does NOT need sub_type — product_type itself expresses it.
    # Earlier code tagged sub_type='duplexer' which was redundant; removed 2026-05-11.
    _r3 = 0
    if _r1 or _r2 or _r3:
        db.session.commit()
        print(f"[migrate] Sprint 0: combiner sub_type tagged: "
              f"same_band={_r1}, cross_band={_r2}, duplexer={_r3}")

    # Backfill 2: single-gateway project -> devices.gateway_id = that gateway id
    # Multi-gateway projects keep gateway_id NULL; ops must assign manually.
    try:
        from app.models.service_account import ServiceAccount as _SA
        gw_by_proj = {}
        for sa in db.session.query(_SA).filter(
            _SA.role == "edge_gateway",
            _SA.deleted_at.is_(None),
        ).all():
            gw_by_proj.setdefault(sa.project_id, []).append(sa.id)

        filled_total = 0
        for pid, gw_ids in gw_by_proj.items():
            if len(gw_ids) == 1 and pid is not None:
                r = db.session.execute(text(
                    "UPDATE devices SET gateway_id = :gid "
                    "WHERE project_id = :pid AND gateway_id IS NULL "
                    "AND deleted_at IS NULL"
                ), {"gid": gw_ids[0], "pid": pid})
                filled_total += r.rowcount
        if filled_total:
            db.session.commit()
            print(f"[migrate] Sprint 0: devices.gateway_id backfilled "
                  f"(single-gateway projects): {filled_total} rows")
    except Exception as _e:
        db.session.rollback()
        print(f"[migrate] Sprint 0: gateway_id backfill skipped: {_e}")

    # Sprint 1 (overview module health-score backbone, 2026-05-11):
    #   - driver_params: +is_health_metric +is_common_metric +health_default_thresholds
    #   - new tables: health_rule_sets / health_score_history / device_telemetry_ts
    #   - default global health_rule_set seed
    dp_cols_s1 = [c["name"] for c in inspect(db.engine).get_columns("driver_params")]
    if "is_health_metric" not in dp_cols_s1:
        db.session.execute(text(
            "ALTER TABLE driver_params ADD COLUMN is_health_metric BOOLEAN NOT NULL DEFAULT FALSE"
        ))
        db.session.commit()
    if "is_common_metric" not in dp_cols_s1:
        db.session.execute(text(
            "ALTER TABLE driver_params ADD COLUMN is_common_metric BOOLEAN NOT NULL DEFAULT FALSE"
        ))
        db.session.commit()
    if "health_default_thresholds" not in dp_cols_s1:
        db.session.execute(text(
            "ALTER TABLE driver_params ADD COLUMN health_default_thresholds JSONB"
        ))
        db.session.commit()

    # G-019.5 (2026-05-15): driver_params.data_class — XML 标记的参数形态分类
    # (config/telemetry/status). 详情抽屉按此字段分块, 老驱动 XML 没填 → NULL.
    if "data_class" not in dp_cols_s1:
        db.session.execute(text(
            "ALTER TABLE driver_params ADD COLUMN data_class VARCHAR(16)"
        ))
        db.session.commit()
        print('[migrate] G-019.5: driver_params.data_class added')

    if not inspect(db.engine).has_table("health_rule_sets"):
        db.session.execute(text("""
            CREATE TABLE health_rule_sets (
                id SERIAL PRIMARY KEY,
                name VARCHAR(128) NOT NULL,
                scope_type VARCHAR(16) NOT NULL,
                scope_id INTEGER,
                weights JSONB NOT NULL,
                param_thresholds JSONB,
                alarm_severity_weights JSONB,
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                version INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT now(),
                updated_at TIMESTAMP DEFAULT now()
            )
        """))
        db.session.commit()
        print('[migrate] Sprint 1: health_rule_sets table created')

    # Sprint 1 fix: default-global INSERT moved out of has_table block — bindparams to avoid
    # SQLAlchemy text() treating JSON colons (e.g. '"online":0.4') as named parameters.
    _has_default = db.session.execute(text(
        "SELECT COUNT(*) FROM health_rule_sets WHERE name=:n"
    ), {"n": "default-global"}).scalar()
    if not _has_default:
        db.session.execute(
            text(
                "INSERT INTO health_rule_sets "
                "(name, scope_type, scope_id, weights, param_thresholds, alarm_severity_weights) "
                "VALUES (:n, :st, NULL, CAST(:w AS JSONB), CAST(:p AS JSONB), CAST(:a AS JSONB))"
            ),
            {
                "n": "default-global",
                "st": "global",
                "w": '{"online":0.4,"alarm":0.3,"param":0.2,"link":0.1}',
                "p": '{}',
                "a": '{"critical":1.0,"major":0.6,"minor":0.3,"warning":0.1}',
            },
        )
        db.session.commit()
        print('[migrate] Sprint 1: default-global health rule inserted')

    # Sprint 1 修正 (2026-05-11): health_rule_sets +included_device_ids (规则级设备白名单)
    hrs_cols_s1f = [c["name"] for c in inspect(db.engine).get_columns("health_rule_sets")]
    if "included_device_ids" not in hrs_cols_s1f:
        db.session.execute(text(
            "ALTER TABLE health_rule_sets ADD COLUMN included_device_ids JSONB DEFAULT '[]'::jsonb"
        ))
        db.session.commit()
        print('[migrate] Sprint 1 fix: health_rule_sets.included_device_ids added')

    # 2+3 重构 A (2026-05-11): alarm_rule_template_items 加 trigger_type 支持参数告警
    ari_cols = [c["name"] for c in inspect(db.engine).get_columns("alarm_rule_template_items")]
    if "trigger_type" not in ari_cols:
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ADD COLUMN trigger_type VARCHAR(16) NOT NULL DEFAULT 'event'"
        ))
        db.session.commit()
        try:
            db.session.execute(text(
                "ALTER TABLE alarm_rule_template_items DROP CONSTRAINT IF EXISTS uq_arti_tpl_pt_ac"
            ))
            db.session.execute(text(
                "ALTER TABLE alarm_rule_template_items ADD CONSTRAINT uq_arti_tpl_pt_tt_ac "
                "UNIQUE (template_id, product_type_id, trigger_type, alarm_code)"
            ))
            db.session.commit()
        except Exception as _e:
            db.session.rollback()
            print(f'[migrate] 2+3 A: constraint swap skipped: {_e}')
        print('[migrate] 2+3 A: alarm_rule_template_items.trigger_type added (+constraint swap)')

    # 2+3 重构 B0 (2026-05-11): 业务类别字段地基 — 3 张表加 category
    # 4 类固化: fault(故障)/performance(性能)/connectivity(连通)/environment(环境)
    # 默认 'fault' 向后兼容, 现有记录全部归到故障类
    for _tbl in ("alarm_codes", "alarm_rule_template_items", "alarms"):
        _cols = [c["name"] for c in inspect(db.engine).get_columns(_tbl)]
        if "category" not in _cols:
            db.session.execute(text(
                f"ALTER TABLE {_tbl} ADD COLUMN category VARCHAR(16) NOT NULL DEFAULT 'fault'"
            ))
            db.session.commit()
            print(f'[migrate] 2+3 B0: {_tbl}.category added (default fault)')

    # 2+3 重构 B1 (2026-05-11): 30 条全局 alarm_codes 按业务类别一次性归类
    # idempotent: connectivity 类还没记录 = 还没分类过
    _conn_cnt = db.session.execute(text(
        "SELECT COUNT(*) FROM alarm_codes WHERE category='connectivity'"
    )).scalar()
    if not _conn_cnt:
        db.session.execute(text(
            "UPDATE alarm_codes SET category='fault' "
            "WHERE code IN ('2','3','4','20')"
        ))
        db.session.execute(text(
            "UPDATE alarm_codes SET category='performance' "
            "WHERE code IN ('5','7','10','11','29','31','32','35')"
        ))
        db.session.execute(text(
            "UPDATE alarm_codes SET category='connectivity' "
            "WHERE code IN ('8','12','14','16','18','21','22','23','24','25')"
        ))
        db.session.execute(text(
            "UPDATE alarm_codes SET category='environment' "
            "WHERE code IN ('1','6','36','37','38','39','40','41')"
        ))
        db.session.commit()
        print('[migrate] 2+3 B1: alarm_codes 30 conds classified (fault=4 perf=8 conn=10 env=8)')

    # 2+3 重构 B2 (2026-05-11): alarm_rule_template_items 加 bound_event_code
    # parameter 类型 item 绑定的 event 告警 code, 用于去重 (实测值过线时合并)
    ari_cols_b2 = [c["name"] for c in inspect(db.engine).get_columns("alarm_rule_template_items")]
    if "bound_event_code" not in ari_cols_b2:
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ADD COLUMN bound_event_code VARCHAR(20)"
        ))
        db.session.commit()
        print('[migrate] 2+3 B2: alarm_rule_template_items.bound_event_code added')

    # G-028 (2026-05-19): alarm_rule_template_items 颗粒度改为 driver_version_id
    # Why: driver_version 是告警配置的真实语义锚点 (driver 变了告警字典就变); product_type 仅是
    # "贴在驱动上的型号标签", 一个 driver_version 适配多型号是常态. UI 重构用大类 Tab + 二级版本 Tab.
    # 改动:
    #   1) 加 driver_version_id 列 (FK driver_versions, nullable — admin 旧数据可能反查不到)
    #   2) UPDATE 反查填值 (product_types.driver_version_id)
    #   3) product_type_id 改 nullable + ON DELETE SET NULL (保留作 audit/legacy)
    #   4) device_type 改 nullable (新 UI 不直接编辑, 由后端按 product_type → device_type 大类反推)
    #   5) DROP 旧唯一约束, CREATE 新约束 (template_id, driver_version_id, trigger_type, alarm_code)
    ari_cols_g028 = [c["name"] for c in inspect(db.engine).get_columns("alarm_rule_template_items")]
    if "driver_version_id" not in ari_cols_g028:
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ADD COLUMN driver_version_id INTEGER "
            "REFERENCES driver_versions(id) ON DELETE CASCADE"
        ))
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_arti_driver_version_id "
            "ON alarm_rule_template_items(driver_version_id) WHERE driver_version_id IS NOT NULL"
        ))
        # 反查回填 (从 product_types.driver_version_id)
        db.session.execute(text("""
            UPDATE alarm_rule_template_items i
               SET driver_version_id = pt.driver_version_id
              FROM product_types pt
             WHERE i.product_type_id = pt.id
               AND pt.driver_version_id IS NOT NULL
               AND i.driver_version_id IS NULL
        """))
        # product_type_id / device_type 放宽 nullable
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ALTER COLUMN product_type_id DROP NOT NULL"
        ))
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ALTER COLUMN device_type DROP NOT NULL"
        ))
        # FK ON DELETE 改 SET NULL (避免删型号级联清模板)
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items "
            "DROP CONSTRAINT IF EXISTS alarm_rule_template_items_product_type_id_fkey"
        ))
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items "
            "ADD CONSTRAINT alarm_rule_template_items_product_type_id_fkey "
            "FOREIGN KEY (product_type_id) REFERENCES product_types(id) ON DELETE SET NULL"
        ))
        # 唯一约束切换
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items DROP CONSTRAINT IF EXISTS uq_arti_tpl_pt_tt_ac"
        ))
        db.session.execute(text(
            "ALTER TABLE alarm_rule_template_items ADD CONSTRAINT uq_arti_tpl_ver_tt_ac "
            "UNIQUE (template_id, driver_version_id, trigger_type, alarm_code)"
        ))
        db.session.commit()
        print('[migrate] G-028: alarm_rule_template_items.driver_version_id + 唯一约束切换')

    # G-029 (2026-05-20): health_rule_sets 老格式数据迁移 + included_alarm_codes 语义变更
    # Why:
    #   - weights JSON 当前是老 4 维 {link, alarm, param, online}, health_calculator 已升级到新 5 维
    #     (online + fault/perf/conn/env), 老 key 不再生效 → 算法走 _DEFAULT_WEIGHTS, 但 UI 显示空
    #   - alarm_severity_weights JSON 是老 {major, minor, warning, critical}, 跟新 {critical, high,
    #     medium, low} 不一致 → 影响告警扣分
    #   - included_alarm_codes 语义从 alarm_codes.code (老数字命名空间) 改为 "v{vid}:{code}"
    #     prefix 数组 (新 driver_alarm_codes 命名空间), 现存数据都是 [] 无需迁移但显式重置
    # 策略: 检测到老 keys → 整体重置为新默认 (admin 可重新配)
    _NEW_WEIGHTS_KEYS = {'fault', 'performance', 'connectivity', 'environment', 'online'}
    _NEW_SEVERITY_KEYS = {'critical', 'high', 'medium', 'low'}
    _DEFAULT_NEW_WEIGHTS = {'fault': 0.40, 'performance': 0.25, 'connectivity': 0.20, 'environment': 0.15}
    _DEFAULT_NEW_SEVERITY = {'critical': 1.0, 'high': 0.7, 'medium': 0.4, 'low': 0.2}
    try:
        from app.models.health import HealthRuleSet as _HRS
        _hrs_all = _HRS.query.all()
        _migrated = 0
        for _hrs in _hrs_all:
            _w_keys = set((_hrs.weights or {}).keys())
            _s_keys = set((_hrs.alarm_severity_weights or {}).keys())
            _changed = False
            # 老 weights → 重置
            if _w_keys and not _w_keys.issubset(_NEW_WEIGHTS_KEYS):
                _hrs.weights = dict(_DEFAULT_NEW_WEIGHTS)
                _changed = True
            # 老 alarm_severity_weights → 重置
            if _s_keys and not _s_keys.issubset(_NEW_SEVERITY_KEYS):
                _hrs.alarm_severity_weights = dict(_DEFAULT_NEW_SEVERITY)
                _changed = True
            # included_alarm_codes 命名空间变更, 旧值清空 (数据本来都 [])
            if _hrs.included_alarm_codes:
                # 检测老格式: 不带 "v{N}:" prefix → 清空
                _bad = [c for c in _hrs.included_alarm_codes
                        if not (isinstance(c, str) and c.startswith('v') and ':' in c)]
                if _bad:
                    _hrs.included_alarm_codes = []
                    _changed = True
            if _changed:
                _migrated += 1
        if _migrated:
            db.session.commit()
            print(f'[migrate] G-029: health_rule_sets 老格式 weights/severity 重置 {_migrated} 条')
    except Exception as _e:
        db.session.rollback()
        print(f'[migrate] G-029: health_rule_sets 数据迁移失败 (跳过): {_e}')

    # 2+3 重构 D (2026-05-11): health_rule_sets 加 included_alarm_codes
    # 规则级告警代码白名单 (空数组 = 全部告警都算)
    hrs_cols = [c["name"] for c in inspect(db.engine).get_columns("health_rule_sets")]
    if "included_alarm_codes" not in hrs_cols:
        db.session.execute(text(
            "ALTER TABLE health_rule_sets ADD COLUMN included_alarm_codes JSONB DEFAULT '[]'::jsonb"
        ))
        db.session.commit()
        print('[migrate] 2+3 D: health_rule_sets.included_alarm_codes added')

    # 补差 (2026-05-11): product_types.driver_version_id → 启用健康度参数维度算法
    pt_cols_for_drv = [c["name"] for c in inspect(db.engine).get_columns("product_types")]
    if "driver_version_id" not in pt_cols_for_drv:
        db.session.execute(text(
            "ALTER TABLE product_types ADD COLUMN driver_version_id INTEGER "
            "REFERENCES driver_versions(id) ON DELETE SET NULL"
        ))
        db.session.commit()
        print('[migrate] 补差: product_types.driver_version_id added')

    if not inspect(db.engine).has_table("health_score_history"):
        db.session.execute(text("""
            CREATE TABLE health_score_history (
                ts TIMESTAMP NOT NULL,
                scope_type VARCHAR(16) NOT NULL,
                scope_id INTEGER NOT NULL,
                score NUMERIC(5,2) NOT NULL,
                rule_set_version INTEGER NOT NULL,
                breakdown JSONB,
                PRIMARY KEY (ts, scope_type, scope_id)
            )
        """))
        db.session.commit()
        try:
            db.session.execute(text(
                "SELECT create_hypertable('health_score_history','ts', if_not_exists => TRUE)"
            ))
            db.session.commit()
        except Exception as _e:
            db.session.rollback()
            print(f'[migrate] Sprint 1: health_score_history hypertable skipped: {_e}')
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_health_score_history_scope "
            "ON health_score_history (scope_type, scope_id, ts DESC)"
        ))
        db.session.commit()
        print('[migrate] Sprint 1: health_score_history created (+hypertable+index)')

    if not inspect(db.engine).has_table("device_telemetry_ts"):
        db.session.execute(text("""
            CREATE TABLE device_telemetry_ts (
                ts TIMESTAMP NOT NULL,
                device_id INTEGER NOT NULL,
                metric VARCHAR(64) NOT NULL,
                value NUMERIC,
                PRIMARY KEY (ts, device_id, metric)
            )
        """))
        db.session.commit()
        try:
            db.session.execute(text(
                "SELECT create_hypertable('device_telemetry_ts','ts', if_not_exists => TRUE)"
            ))
            db.session.commit()
        except Exception as _e:
            db.session.rollback()
            print(f'[migrate] Sprint 1: device_telemetry_ts hypertable skipped: {_e}')
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_device_telemetry_ts_device_metric "
            "ON device_telemetry_ts (device_id, metric, ts DESC)"
        ))
        db.session.commit()
        print('[migrate] Sprint 1: device_telemetry_ts created (+hypertable+index)')

    # Sprint 4 T1: 拓扑画布/节点/连线表已通过 SQL 直接建 (避免 startup DDL 死锁),
    # 模型已在 app/models/topology.py 注册到 metadata, 此处不再走 startup migration

    # 5.13: topology_nodes 加 member_layout JSON (聚合展开后 member 自定义偏移持久化)
    try:
        topo_node_cols = {c['name'] for c in inspect(db.engine).get_columns('topology_nodes')}
        if 'member_layout' not in topo_node_cols:
            db.session.execute(text('ALTER TABLE topology_nodes ADD COLUMN member_layout JSON'))
            db.session.commit()
            print('[migrate] topology_nodes.member_layout added')
    except Exception as e:
        print(f'[migrate] topology_nodes.member_layout migration skipped: {e}')

    # 2026-05-26: topology_canvases 加 scope (大屏/设备中心独立画布) — 历史数据默认 'big-screen'
    try:
        topo_canvas_cols = {c['name'] for c in inspect(db.engine).get_columns('topology_canvases')}
        if 'scope' not in topo_canvas_cols:
            db.session.execute(text(
                "ALTER TABLE topology_canvases ADD COLUMN scope VARCHAR(32) "
                "NOT NULL DEFAULT 'big-screen'"
            ))
            db.session.commit()
            print('[migrate] topology_canvases.scope added (default big-screen)')
    except Exception as e:
        print(f'[migrate] topology_canvases.scope migration skipped: {e}')


    if 'description' not in proj_cols:
        db.session.execute(text('ALTER TABLE projects ADD COLUMN description TEXT DEFAULT \'\''))
        db.session.commit()
    if 'construction_unit_id' not in proj_cols:
        db.session.execute(text(
            'ALTER TABLE projects ADD COLUMN construction_unit_id INTEGER '
            'REFERENCES work_units(id) ON DELETE SET NULL'
        ))
        db.session.commit()

    # A'. 三方单位改为内嵌文本 (4 字段 × 3 单位)
    # 先 ADD 新列, 再从老 FK 回填, 再 DROP 老 FK. 保证 ORM SELECT 新列时 DB 已就绪.
    proj_cols_now = {c['name'] for c in inspect(db.engine).get_columns('projects')}
    for unit in ('construction', 'engineering', 'operating'):
        for field, length in (('name', 255), ('leader', 100), ('phone', 64), ('email', 128)):
            col = f'{unit}_unit_{field}'
            if col not in proj_cols_now:
                db.session.execute(text(
                    f"ALTER TABLE projects ADD COLUMN {col} VARCHAR({length}) DEFAULT ''"
                ))
    db.session.commit()

    proj_cols_now = {c['name'] for c in inspect(db.engine).get_columns('projects')}
    has_old_fk = any(f'{u}_unit_id' in proj_cols_now for u in ('construction', 'engineering', 'operating'))
    if has_old_fk and inspect(db.engine).has_table('work_units'):
        for unit in ('construction', 'engineering', 'operating'):
            fk_col = f'{unit}_unit_id'
            if fk_col in proj_cols_now:
                db.session.execute(text(f"""
                    UPDATE projects p SET
                      {unit}_unit_name   = COALESCE(NULLIF(p.{unit}_unit_name,''),   COALESCE(wu.name,'')),
                      {unit}_unit_leader = COALESCE(NULLIF(p.{unit}_unit_leader,''), COALESCE(wu.leader,'')),
                      {unit}_unit_phone  = COALESCE(NULLIF(p.{unit}_unit_phone,''),  COALESCE(wu.contact,''))
                    FROM work_units wu
                    WHERE p.{fk_col} = wu.id
                """))
        db.session.commit()

    for fk_col in ('construction_unit_id', 'engineering_unit_id', 'operating_unit_id'):
        if fk_col in proj_cols_now:
            db.session.execute(text(f'ALTER TABLE projects DROP COLUMN IF EXISTS {fk_col}'))
    db.session.commit()

    # B. Department 加 parent_id (树形)
    dep_cols = [c['name'] for c in inspect(db.engine).get_columns('departments')]
    if 'parent_id' not in dep_cols:
        db.session.execute(text(
            'ALTER TABLE departments ADD COLUMN parent_id INTEGER '
            'REFERENCES departments(id) ON DELETE SET NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS ix_departments_parent_id ON departments(parent_id)'
        ))
        db.session.commit()

    # C. Personnel 加 department_id + title, 并 drop 老 department 字符串字段
    p_cols = [c['name'] for c in inspect(db.engine).get_columns('personnel')]
    if 'department_id' not in p_cols:
        db.session.execute(text(
            'ALTER TABLE personnel ADD COLUMN department_id INTEGER '
            'REFERENCES departments(id) ON DELETE SET NULL'
        ))
        db.session.execute(text(
            'CREATE INDEX IF NOT EXISTS ix_personnel_department_id ON personnel(department_id)'
        ))
        # 尝试按老 department 字符串名匹配 departments.name 迁移
        db.session.execute(text('''
            UPDATE personnel p
               SET department_id = d.id
              FROM departments d
             WHERE d.deleted_at IS NULL
               AND d.name = p.department
               AND (p.project_id = d.project_id OR p.project_id IS NULL)
        '''))
        db.session.commit()
    if 'title' not in p_cols:
        db.session.execute(text("ALTER TABLE personnel ADD COLUMN title VARCHAR(100) DEFAULT ''"))
        db.session.commit()
    # drop 老 department 字符串 (观察期已过, 用户明确要求直接清理)
    p_cols2 = [c['name'] for c in inspect(db.engine).get_columns('personnel')]
    if 'department' in p_cols2:
        db.session.execute(text('ALTER TABLE personnel DROP COLUMN department'))
        db.session.commit()

    # C.2 (2026-05-25): personnel.department_id 强制必填 + FK 改 RESTRICT
    # 背景: 70 条孤儿人员 (department_id IS NULL) 已于 2026-05-25 备份+清理, 组织构建为唯一数据源.
    # 老 FK ON DELETE SET NULL 会让 NOT NULL 约束在删部门时崩, 必须改 RESTRICT.
    dep_col = next((c for c in inspect(db.engine).get_columns('personnel') if c['name'] == 'department_id'), None)
    if dep_col and dep_col.get('nullable'):
        null_cnt = db.session.execute(text(
            'SELECT COUNT(*) FROM personnel WHERE department_id IS NULL AND deleted_at IS NULL'
        )).scalar()
        if null_cnt == 0:
            fk_rows = db.session.execute(text(
                "SELECT conname FROM pg_constraint "
                "WHERE conrelid='personnel'::regclass AND contype='f' "
                "AND conkey @> ARRAY[(SELECT attnum FROM pg_attribute "
                "WHERE attrelid='personnel'::regclass AND attname='department_id')]::int2[]"
            )).fetchall()
            for row in fk_rows:
                db.session.execute(text(f'ALTER TABLE personnel DROP CONSTRAINT {row[0]}'))
            db.session.execute(text(
                'ALTER TABLE personnel ADD CONSTRAINT fk_personnel_department '
                'FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT'
            ))
            db.session.execute(text(
                'ALTER TABLE personnel ALTER COLUMN department_id SET NOT NULL'
            ))
            db.session.commit()

    # D. DROP 3 张废弃 M2M 表 (项目的工程/维保/联系人 已改用 WorkUnit 三方)
    for m2m in ('project_engineering_users', 'project_maintenance_users', 'project_contact_users'):
        if inspect(db.engine).has_table(m2m):
            db.session.execute(text(f'DROP TABLE IF EXISTS {m2m} CASCADE'))
            db.session.commit()

    # E. 本地单项目清理: 硬删除除 id=1 (SH0001 上海虹桥国家会展中心) 外的所有项目
    # 只在存在多项目时执行一次 (幂等保护)
    from app.models.org import Project as _Proj
    proj_count = db.session.query(_Proj).count()
    if proj_count > 1:
        import logging as _log
        _log.info('项目信息重构: 检测到 %d 个项目, 保留 id=1, 硬删其它', proj_count)
        # 先删跟踪任务: personnel/devices/alarms/... 的 project_id SET NULL (CASCADE/SET NULL 已有)
        # systems/departments 会 CASCADE; service_accounts 只引用 id 不会阻塞 (没 project_id=非1 数据)
        db.session.execute(text('DELETE FROM projects WHERE id != 1'))
        db.session.commit()

    # Multi-project context: add project_id FK to tables that lack it
    for tbl in ('personnel', 'recordings', 'patrol_routes', 'patrol_plans',
                'patrol_tasks', 'work_orders', 'alarms',
                'areas', 'floors', 'patrol_checkpoints'):
        if insp.has_table(tbl):
            cols = [c['name'] for c in insp.get_columns(tbl)]
            if 'project_id' not in cols:
                db.session.execute(text(
                    f'ALTER TABLE {tbl} ADD COLUMN project_id INTEGER '
                    f'REFERENCES projects(id) ON DELETE SET NULL'
                ))
    db.session.commit()

    # ---------- project_id 归一化: 本地单项目, 所有悬空 project_id 挂到 id=1 ----------
    # (老的多项目映射补丁已移除, 那些项目已在 "项目信息重构" 阶段被硬删)
    from app.models.org import Project as _P
    anchor = db.session.query(_P).order_by(_P.id.asc()).first()
    anchor_id = anchor.id if anchor else None
    if anchor_id:
        for tbl in ('personnel', 'recordings', 'patrol_routes', 'patrol_plans',
                    'patrol_tasks', 'work_orders', 'areas', 'floors',
                    'patrol_checkpoints'):
            if insp.has_table(tbl):
                db.session.execute(text(
                    f'UPDATE {tbl} SET project_id = :aid WHERE project_id IS NULL'
                ), {'aid': anchor_id})
    db.session.commit()

    # 清理已废弃的 3 张 M2M 表 (项目信息重构后模型已不再引用; DROP IF EXISTS 幂等)
    for tbl in ('project_engineering_users', 'project_maintenance_users', 'project_contact_users'):
        db.session.execute(db.text(f'DROP TABLE IF EXISTS {tbl} CASCADE'))
    db.session.commit()


    # 项目编号升级到 NF-ULID (全局唯一, 作上级云平台接入标识)
    # 非 NF- 前缀的历史 code (SH0001, P20260423001 等) 原地重写成新 ULID
    from app.utils.ulid import project_code as _new_code
    legacy_rows = db.session.execute(text(
        "SELECT id, code FROM projects WHERE code NOT LIKE 'NF-%' AND deleted_at IS NULL"
    )).fetchall()
    if legacy_rows:
        import logging as _log
        for row in legacy_rows:
            new_code = _new_code()
            db.session.execute(
                text('UPDATE projects SET code = :new_code WHERE id = :id'),
                {'new_code': new_code, 'id': row.id},
            )
            _log.info('[migration] project %s code: %s -> %s', row.id, row.code, new_code)
        db.session.commit()

    # Seed alarm_codes once (idempotent: skip if table already populated)
    if AlarmCode.query.count() == 0:
        from app.utils.alarm_codes import ALARM_CODES
        for entry in ALARM_CODES:
            db.session.add(AlarmCode(
                code=entry['code'],
                name=entry['name'],
                level=entry['level'],
            ))
        db.session.commit()

    # Phase 5: beacons 表 (蓝牙信标管理)
    from app.models.beacon import Beacon
    if not insp.has_table('beacons'):
        db.session.execute(text(
            '''CREATE TABLE IF NOT EXISTS beacons (
                id          SERIAL PRIMARY KEY,
                floor_id    INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
                anchor_x    DOUBLE PRECISION NOT NULL,
                anchor_y    DOUBLE PRECISION NOT NULL,
                major       INTEGER NOT NULL,
                minor       INTEGER NOT NULL,
                tx_power    INTEGER DEFAULT -59,
                name        VARCHAR(100),
                mac_address VARCHAR(17),
                created_at  TIMESTAMP,
                updated_at  TIMESTAMP,
                CONSTRAINT uq_beacons_floor_major_minor UNIQUE (floor_id, major, minor)
            )'''
        ))
        db.session.commit()

    # Wave 2: image_width/height 回填 (幂等)
    # 历史 floor 因为容器内没装 Pillow, save_floor_image 写入 NULL.
    # 现在 Pillow 装上了, 回扫这些 floor 把图纸尺寸补上.
    try:
        from app.models.area import Floor
        import os
        from flask import current_app
        targets = Floor.query.filter(
            Floor.image_path.isnot(None),
            Floor.image_width.is_(None),
            Floor.deleted_at.is_(None),
        ).all()
        if targets:
            updated = 0
            upload_dir = current_app.config.get('UPLOAD_FOLDER', '/app/uploads')
            for fl in targets:
                full = os.path.join(upload_dir, fl.image_path)
                if not os.path.isfile(full):
                    continue
                w = h = None
                # 先用 Pillow (PNG/JPG)
                try:
                    from PIL import Image
                    with Image.open(full) as img:
                        w, h = img.size
                except Exception:
                    pass
                # SVG / 其他 fallback: 用 PyMuPDF (fitz) 渲染拿尺寸
                if not w:
                    try:
                        import fitz
                        doc = fitz.open(full)
                        page = doc[0]
                        w, h = int(page.rect.width), int(page.rect.height)
                        doc.close()
                    except Exception:
                        pass
                if w and h:
                    fl.image_width = w
                    fl.image_height = h
                    updated += 1
            if updated:
                db.session.commit()
                print(f'[migrate] image dim backfilled for {updated} floors')
    except Exception as _e:
        # 不让 backfill 失败阻塞启动
        db.session.rollback()
        print(f'[migrate] image dim backfill skipped: {_e}')

    # Sprint A.1: 设备管理 schema 升级
    # 1) device_type_dict 字典表
    if not insp.has_table('device_type_dict'):
        db.session.execute(text(
            """CREATE TABLE IF NOT EXISTS device_type_dict (
                id          SERIAL PRIMARY KEY,
                code        VARCHAR(32) NOT NULL UNIQUE,
                name        VARCHAR(64) NOT NULL,
                icon        VARCHAR(50),
                sort_order  INTEGER DEFAULT 50,
                deleted_at  TIMESTAMP
            )"""
        ))
        db.session.commit()
        # seed 8 条 (5 驱动类 + 对讲机 + 天线 + BLE 信标)
        for i, (code, name, icon, sort) in enumerate([
            ('channel_machine',      '信道机',         'radio',     10),
            ('digital_optical_near', '数字光纤近端机',  'router',    20),
            ('digital_optical_far',  '数字光纤远端机',  'router',    21),
            ('analog_optical_near',  '模拟光纤近端机',  'router',    30),
            ('analog_optical_far',   '模拟光纤远端机',  'router',    31),
            ('walkie_talkie',        '对讲机',         'radio',     40),
            ('antenna',              '天线',           'antenna',   50),
            ('ble_beacon',           'BLE 信标',       'bluetooth', 60),
            # 兼容现有 product_types: 近端机/远端机/合路器/分路器
            ('near_end_machine',     '近端机',         'router',    25),
            ('far_end_machine',      '远端机',         'router',    26),
            ('combiner',             '合路器',         'antenna',   70),
            ('splitter',             '分路器',         'antenna',   71),
        ]):
            db.session.execute(text(
                "INSERT INTO device_type_dict (code, name, icon, sort_order) VALUES (:c, :n, :i, :s) ON CONFLICT (code) DO NOTHING"
            ), {'c': code, 'n': name, 'i': icon, 's': sort})
        db.session.commit()
        print('[migrate] device_type_dict created + seeded 12 rows')

    # 2) product_types 加 capabilities (JSON)
    pt_cols = {c['name'] for c in insp.get_columns('product_types')}
    if 'capabilities' not in pt_cols:
        db.session.execute(text(
            "ALTER TABLE product_types ADD COLUMN capabilities JSON DEFAULT '[]'::json"
        ))
        db.session.commit()
        # 历史数据回填: 按 product_type 推导默认 capabilities
        cap_map = {
            '信道机':   ['driver_managed', 'fixed_position'],
            '近端机':   ['driver_managed', 'fixed_position'],
            '远端机':   ['driver_managed', 'fixed_position'],
            '对讲机':   ['manual_managed', 'mobile_position', 'voice_talkie', 'bindable_personnel'],
            '合路器':   ['manual_managed', 'fixed_position', 'antenna_radiator'],
            '分路器':   ['manual_managed', 'fixed_position', 'antenna_radiator'],
            '智能座充': ['manual_managed', 'fixed_position'],
            '双工器':   ['manual_managed', 'fixed_position', 'antenna_radiator'],
            '未知':     ['manual_managed'],
            '天线':     ['manual_managed', 'fixed_position', 'antenna_radiator'],
            'BLE 信标': ['manual_managed', 'fixed_position', 'ble_locator'],
        }
        import json as _json
        for ptype, caps in cap_map.items():
            db.session.execute(text(
                "UPDATE product_types SET capabilities = CAST(:c AS JSON) WHERE product_type = :p AND (capabilities IS NULL OR capabilities::text = '[]')"
            ), {'c': _json.dumps(caps), 'p': ptype})
        db.session.commit()
        print('[migrate] product_types.capabilities added + backfilled')

    # Sprint A.6: product_types 加 frequency_range / transmit_power 结构化字段
    pt_cols2 = {c['name'] for c in insp.get_columns('product_types')}
    if 'frequency_range' not in pt_cols2:
        db.session.execute(text("ALTER TABLE product_types ADD COLUMN frequency_range VARCHAR(100)"))
    if 'transmit_power' not in pt_cols2:
        db.session.execute(text("ALTER TABLE product_types ADD COLUMN transmit_power VARCHAR(50)"))
    db.session.commit()
    # 从 spec 文本里 regex 抽取 (一次性回填 frequency_range IS NULL 的)
    try:
        from app.models.device import ProductType
        import re as _re
        targets = ProductType.query.filter(
            ProductType.deleted_at.is_(None),
            ProductType.spec.isnot(None),
            ProductType.frequency_range.is_(None),
        ).all()
        updated = 0
        for pt in targets:
            spec = pt.spec or ''
            # 频率范围: 例 "频率范围：:157.3-160.6/163.0-166.3MHz" or "150-160MHz"
            mfreq = _re.search(r'(?:频率范围[:：\s]*)([0-9./\-]+)\s*[Mm][Hh][Zz]', spec)
            if not mfreq:
                # fallback: 名称里抓 (eg "150MHz")
                mfreq = _re.search(r'([0-9./\-]+)\s*[Mm][Hh][Zz]', (pt.name or '') + ' ' + spec)
            if mfreq:
                pt.frequency_range = mfreq.group(1).strip().rstrip('.') + ' MHz'
            # 功率: "单端口承载功率：50W" or "10W"
            mpwr = _re.search(r'(?:功率|承载功率|发射功率)[:：\s]*([0-9.]+)\s*[Ww]', spec)
            if not mpwr:
                mpwr = _re.search(r'(\d+)\s*[Ww](?:[^A-Za-z]|$)', (pt.name or '') + ' ' + spec)
            if mpwr:
                pt.transmit_power = mpwr.group(1).strip() + 'W'
            if mfreq or mpwr:
                updated += 1
        if updated:
            db.session.commit()
            print(f'[migrate] product_types freq/power backfilled for {updated} rows')
    except Exception as _e:
        db.session.rollback()
        print(f'[migrate] freq/power backfill skipped: {_e}')

    # 4) devices 加 BLE 字段 (Sprint A.1 补充: beacons 收口需要)
    dev_cols_for_ble = {c['name'] for c in insp.get_columns('devices')}
    ble_added = []
    for col_name, col_sql in [
        ('major', 'INTEGER'),
        ('minor', 'INTEGER'),
        ('tx_power', 'INTEGER'),
        ('mac_address', 'VARCHAR(17)'),
    ]:
        if col_name not in dev_cols_for_ble:
            db.session.execute(text(f'ALTER TABLE devices ADD COLUMN {col_name} {col_sql}'))
            ble_added.append(col_name)
    if ble_added:
        db.session.commit()
        print(f'[migrate] devices BLE cols added: {ble_added}')

    # 3) devices 加 source + gateway_id
    dev_cols = {c['name'] for c in insp.get_columns('devices')}
    added_dev = []
    if 'source' not in dev_cols:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN source VARCHAR(20) DEFAULT 'manual'"
        ))
        added_dev.append('source')
    if 'gateway_id' not in dev_cols:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN gateway_id INTEGER"
        ))
        added_dev.append('gateway_id')
    if 'last_seen_at' not in dev_cols:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN last_seen_at TIMESTAMP"
        ))
        added_dev.append('last_seen_at')
    if added_dev:
        db.session.commit()
        # 历史回填: device_code 非空 -> source=edge_confirmed
        db.session.execute(text(
            "UPDATE devices SET source = 'edge_confirmed' WHERE device_code IS NOT NULL AND deleted_at IS NULL AND source = 'manual'"
        ))
        db.session.commit()
        print(f'[migrate] devices added cols: {added_dev}')

    # ── Sprint 1: IconCategory + IconAsset + BuildingMarker + ProductType.icon fields ──
    # Sprint 1: IconCategory + IconAsset + BuildingMarker + ProductType.icon fields
    from app.models.icon_category import IconCategory
    from app.models.icon_asset import IconAsset
    from app.models.building_marker import BuildingMarker

    if not insp.has_table('icon_categories'):
        IconCategory.__table__.create(db.engine)
        print('[migrate] icon_categories table created')

    if not insp.has_table('icon_assets'):
        IconAsset.__table__.create(db.engine)
        print('[migrate] icon_assets table created')

    if insp.has_table('icon_assets'):
        ia_cols = {c['name'] for c in insp.get_columns('icon_assets')}
        if 'bg_opacity' not in ia_cols:
            db.session.execute(text('ALTER TABLE icon_assets ADD COLUMN bg_opacity INTEGER DEFAULT 20'))
            db.session.commit()
            print('[migrate] icon_assets.bg_opacity added')

    if not insp.has_table('building_markers'):
        BuildingMarker.__table__.create(db.engine)
        print('[migrate] building_markers table created')

    # ProductType: add positionable / device_category / icon_asset_id / display_color
    pt_cols_s1 = {c['name'] for c in insp.get_columns('product_types')}
    if 'positionable' not in pt_cols_s1:
        db.session.execute(text('ALTER TABLE product_types ADD COLUMN positionable BOOLEAN DEFAULT FALSE NOT NULL'))
        db.session.commit()
        print('[migrate] product_types.positionable added')
    if 'device_category' not in pt_cols_s1:
        db.session.execute(text('ALTER TABLE product_types ADD COLUMN device_category VARCHAR(32)'))
        db.session.commit()
        print('[migrate] product_types.device_category added')
    if 'icon_asset_id' not in pt_cols_s1:
        db.session.execute(text(
            'ALTER TABLE product_types ADD COLUMN icon_asset_id INTEGER '
            'REFERENCES icon_assets(id) ON DELETE SET NULL'
        ))
        db.session.commit()
        print('[migrate] product_types.icon_asset_id added')
    if 'display_color' not in pt_cols_s1:
        db.session.execute(text('ALTER TABLE product_types ADD COLUMN display_color VARCHAR(7)'))
        db.session.commit()
        print('[migrate] product_types.display_color added')

    # ── 默认 IconCategory 种子 (11 条预置子类) ──
    if IconCategory.query.count() == 0:
        seed_categories = [
            # 设备类
            ('device', 'bluetooth_node', '蓝牙定位节点', '#1976D2', 10),
            ('device', 'rf_communication', '通信射频', '#43A047', 20),
            ('device', 'signal_amplifier', '信号增强', '#FB8C00', 30),
            # 建筑标识物类 (Sprint 2.1: video/access/patrol 从 device 迁来)
            ('building_marker', 'vertical_traffic', '垂直交通', '#1565C0', 110),
            ('building_marker', 'exit_evacuation', '出入口/疏散', '#388E3C', 120),
            ('building_marker', 'fire_safety', '消防安全', '#D32F2F', 130),
            ('building_marker', 'service_facility', '服务设施', '#616161', 140),
            ('building_marker', 'video_surveillance', '视频监控', '#8E24AA', 150),
            ('building_marker', 'access_control', '出入口控制', '#757575', 160),
            ('building_marker', 'patrol', '巡检设备', '#6D4C41', 170),
        ]
        for cat, sub, name, color, order in seed_categories:
            db.session.add(IconCategory(
                category=cat, sub_category=sub, name=name,
                icon_color=color, sort_order=order,
                is_system=True, is_active=True,
            ))
        db.session.commit()
        print('[migrate] icon_categories seeded with 10 system rows')

    # ── Sprint 2.1 一次性数据迁移 (idempotent) ──
    # 1) 删除 system 大类 (空分类, 业务上不需要)
    sys_cat = IconCategory.query.filter_by(category='system').first()
    if sys_cat:
        if IconAsset.query.filter_by(category_id=sys_cat.id).count() == 0:
            db.session.delete(sys_cat)
            db.session.commit()
            print('[migrate] removed system/misc IconCategory (empty)')
        else:
            print('[migrate] system category has assets, skip delete')
    # 2) 把 video_surveillance / access_control / patrol 从 device 迁到 building_marker
    _sprint21_migrate_subs = [
        ('video_surveillance', 150),
        ('access_control',     160),
        ('patrol',             170),
    ]
    _migrated = 0
    for sub, new_order in _sprint21_migrate_subs:
        cat = IconCategory.query.filter_by(category='device', sub_category=sub).first()
        if cat:
            cat.category = 'building_marker'
            cat.sort_order = new_order
            _migrated += 1
    if _migrated:
        db.session.commit()
        print(f'[migrate] moved {_migrated} sub_categories: device → building_marker')

    # ── 默认 IconAsset 种子 (emoji 占位, 后期可换 PNG) ──
    if IconAsset.query.count() == 0:
        # 按 sub_category 取 IconCategory.id
        cat_map = {(c.category, c.sub_category): c.id for c in IconCategory.query.all()}
        seed_assets = [
            # 设备类 (emoji 占位)
            ('iBeacon 信标', ('device', 'bluetooth_node'), '📡', '#1976D2'),  # 📡
            ('蓝牙天线', ('device', 'bluetooth_node'), '📶', '#1976D2'),       # 📶
            ('BLE Gateway', ('device', 'bluetooth_node'), '🛜', '#1976D2'),    # 🛜
            ('信道机', ('device', 'rf_communication'), '📻', '#43A047'),       # 📻
            ('合路器', ('device', 'rf_communication'), '🔀', '#43A047'),       # 🔀
            ('分路器', ('device', 'rf_communication'), '🔁', '#43A047'),       # 🔁
            ('直放站', ('device', 'signal_amplifier'), '📶', '#FB8C00'),       # 📶
            ('摄像头', ('device', 'video_surveillance'), '📷', '#8E24AA'),     # 📷
            ('NVR', ('device', 'video_surveillance'), '📹', '#8E24AA'),        # 📹
            ('闸机', ('device', 'access_control'), '🚧', '#757575'),           # 🚧
            ('读卡器', ('device', 'access_control'), '💳', '#757575'),         # 💳
            ('巡检节点', ('device', 'patrol'), '🔍', '#6D4C41'),               # 🔍
            # 建筑标识物 (emoji 占位)
            ('楼梯', ('building_marker', 'vertical_traffic'), '🪜', '#1565C0'), # 🪜
            ('电梯', ('building_marker', 'vertical_traffic'), '🛗', '#1565C0'), # 🛗
            ('扶梯', ('building_marker', 'vertical_traffic'), '⬆', '#1565C0'), # ⬆
            ('大门', ('building_marker', 'exit_evacuation'), '🚪', '#388E3C'),  # 🚪
            ('安全出口', ('building_marker', 'exit_evacuation'), '🚪', '#388E3C'),
            ('紧急出口', ('building_marker', 'exit_evacuation'), '🚨', '#F57C00'),
            ('消防楼梯', ('building_marker', 'fire_safety'), '🔥', '#D32F2F'),  # 🔥
            ('卫生间', ('building_marker', 'service_facility'), '🚻', '#616161'),# 🚻
        ]
        for name, (cat, sub), emoji, color in seed_assets:
            cat_id = cat_map.get((cat, sub))
            if not cat_id:
                continue
            db.session.add(IconAsset(
                name=name, category_id=cat_id,
                file_path=None,
                file_url=f'emoji:{emoji}',  # 前端识别 emoji: 前缀做 emoji 渲染
                file_format='emoji',
                file_size=0,
                display_color=color,
                is_system=True, is_active=True,
            ))
        db.session.commit()
        print(f'[migrate] icon_assets seeded with {len(seed_assets)} emoji-placeholder rows')

    # G-031 (2026-05-20): 告警降噪规则 schema
    if not inspect(db.engine).has_table('alarm_noise_rules'):
        db.session.execute(text('''
            CREATE TABLE alarm_noise_rules (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                description TEXT DEFAULT '',
                rule_type VARCHAR(16) NOT NULL,
                scope_type VARCHAR(16) NOT NULL DEFAULT 'global',
                scope_id INTEGER,
                alarm_codes JSONB DEFAULT '[]'::jsonb,
                driver_version_id INTEGER REFERENCES driver_versions(id) ON DELETE SET NULL,
                params JSONB NOT NULL DEFAULT '{}'::jsonb,
                exclude_from_health BOOLEAN NOT NULL DEFAULT TRUE,
                enabled BOOLEAN NOT NULL DEFAULT TRUE,
                priority INTEGER NOT NULL DEFAULT 100,
                created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                deleted_at TIMESTAMPTZ
            )
        '''))
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_anr_active ON alarm_noise_rules(rule_type, enabled, deleted_at) WHERE deleted_at IS NULL"
        ))
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_anr_scope ON alarm_noise_rules(scope_type, scope_id) WHERE deleted_at IS NULL"
        ))
        db.session.commit()
        print('[migrate] G-031: alarm_noise_rules created (+2 indexes)')

    if not inspect(db.engine).has_table('alarm_maintenance_windows'):
        db.session.execute(text('''
            CREATE TABLE alarm_maintenance_windows (
                id SERIAL PRIMARY KEY,
                rule_id INTEGER NOT NULL REFERENCES alarm_noise_rules(id) ON DELETE CASCADE,
                start_at TIMESTAMPTZ NOT NULL,
                end_at TIMESTAMPTZ NOT NULL,
                note TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        '''))
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_amw_active ON alarm_maintenance_windows(start_at, end_at)"
        ))
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_amw_rule ON alarm_maintenance_windows(rule_id)"
        ))
        db.session.commit()
        print('[migrate] G-031: alarm_maintenance_windows created (+2 indexes)')

    alarms_cols_g031 = {c['name'] for c in inspect(db.engine).get_columns('alarms')}
    g031_alarms_added = []
    if 'suppressed_by' not in alarms_cols_g031:
        db.session.execute(text(
            "ALTER TABLE alarms ADD COLUMN suppressed_by INTEGER REFERENCES alarm_noise_rules(id) ON DELETE SET NULL"
        ))
        g031_alarms_added.append('suppressed_by')
    if 'suppressed_reason' not in alarms_cols_g031:
        db.session.execute(text("ALTER TABLE alarms ADD COLUMN suppressed_reason VARCHAR(16)"))
        g031_alarms_added.append('suppressed_reason')
    if 'suppressed_at' not in alarms_cols_g031:
        db.session.execute(text("ALTER TABLE alarms ADD COLUMN suppressed_at TIMESTAMPTZ"))
        g031_alarms_added.append('suppressed_at')
    if 'correlation_root' not in alarms_cols_g031:
        db.session.execute(text(
            "ALTER TABLE alarms ADD COLUMN correlation_root INTEGER REFERENCES alarms(id) ON DELETE SET NULL"
        ))
        g031_alarms_added.append('correlation_root')
    if 'suppressed_count' not in alarms_cols_g031:
        db.session.execute(text(
            "ALTER TABLE alarms ADD COLUMN suppressed_count INTEGER NOT NULL DEFAULT 0"
        ))
        g031_alarms_added.append('suppressed_count')
    if 'affects_health' not in alarms_cols_g031:
        db.session.execute(text(
            "ALTER TABLE alarms ADD COLUMN affects_health BOOLEAN NOT NULL DEFAULT TRUE"
        ))
        g031_alarms_added.append('affects_health')
    if g031_alarms_added:
        db.session.commit()
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_alarms_visible ON alarms(status, suppressed_by) WHERE suppressed_by IS NULL"
        ))
        db.session.commit()
        print(f'[migrate] G-031: alarms added cols: {g031_alarms_added}')

    hsh_cols_g031 = {c['name'] for c in inspect(db.engine).get_columns('health_score_history')}
    if 'denoise_enabled' not in hsh_cols_g031:
        db.session.execute(text(
            "ALTER TABLE health_score_history ADD COLUMN denoise_enabled BOOLEAN NOT NULL DEFAULT FALSE"
        ))
        db.session.commit()
        print('[migrate] G-031: health_score_history added denoise_enabled')

    # G-031 A.2: alarm_events hypertable (TimescaleDB) + index
    if not inspect(db.engine).has_table('alarm_events'):
        db.session.execute(text('''
            CREATE TABLE alarm_events (
                id BIGSERIAL,
                alarm_id INTEGER NOT NULL REFERENCES alarms(id) ON DELETE CASCADE,
                device_id INTEGER NOT NULL,
                alarm_code VARCHAR(20) NOT NULL,
                event_type VARCHAR(16) NOT NULL,
                occurred_at TIMESTAMPTZ NOT NULL,
                PRIMARY KEY (id, occurred_at)
            )
        '''))
        db.session.commit()
        try:
            db.session.execute(text(
                "SELECT create_hypertable('alarm_events','occurred_at', chunk_time_interval => INTERVAL '7 days', if_not_exists => TRUE)"
            ))
            db.session.commit()
        except Exception as _e:
            db.session.rollback()
            print(f'[migrate] G-031: alarm_events hypertable skipped: {_e}')
        db.session.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_ae_device_code_ts ON alarm_events(device_id, alarm_code, occurred_at DESC)"
        ))
        db.session.commit()
        print('[migrate] G-031 A.2: alarm_events hypertable created (+index)')

    # Sprint S3-1 (2026-05-23): 用户看板 + 卡片
    from app.models.user_dashboard import UserDashboard, UserDashboardCard  # noqa: F401
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS user_dashboards (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name VARCHAR(64) NOT NULL,
            tab_order INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        );
    """))
    db.session.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_user_dashboards_user_id ON user_dashboards(user_id);
    """))
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS user_dashboard_cards (
            id SERIAL PRIMARY KEY,
            dashboard_id INTEGER NOT NULL REFERENCES user_dashboards(id) ON DELETE CASCADE,
            device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
            metric VARCHAR(64) NOT NULL,
            display_mode VARCHAR(16) NOT NULL DEFAULT 'current',
            card_order INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """))
    db.session.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_user_dashboard_cards_dashboard_id ON user_dashboard_cards(dashboard_id);
    """))
    db.session.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_user_dashboard_cards_device_id ON user_dashboard_cards(device_id);
    """))
    db.session.commit()
    print('[migrate] Sprint S3-1: user_dashboards + user_dashboard_cards tables ready')
    # RTP-PL S2 T1 (2026-05-29): favorites table
    from app.models.favorite import Favorite  # noqa: F401
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS favorites (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            entity_type VARCHAR(20) NOT NULL,
            entity_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT NOW(),
            CONSTRAINT uq_favorites_user_entity UNIQUE (user_id, entity_type, entity_id)
        );
    """))
    db.session.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_favorites_user_id ON favorites(user_id);
    """))
    db.session.commit()
    print('[migrate] RTP-PL S2 T1: favorites table ready')

    # === 定位中台 Spec A (LOC-A): devices.positioning_capability ===
    try:
        db.session.execute(text(
            "ALTER TABLE devices ADD COLUMN IF NOT EXISTS positioning_capability VARCHAR(32)"))
        db.session.execute(text(
            "COMMENT ON COLUMN devices.positioning_capability IS "
            "'定位能力声明 (规格属性). 取值: single_beacon/multi_beacon_rssi/gps/fusion/static/NULL'"))
        # 回填 (幂等: 仅填 NULL, 不覆盖人工已配)
        db.session.execute(text(
            "UPDATE devices SET positioning_capability='static' "
            "WHERE device_type IN ('信标','天线') AND positioning_capability IS NULL"))
        db.session.execute(text(
            "UPDATE devices SET positioning_capability='single_beacon' "
            "WHERE device_type='对讲机' AND positioning_capability IS NULL"))
        db.session.commit()
        print('[migrate] LOC-A positioning_capability added + backfilled')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-A positioning_capability skipped: {e}')

    # === LOC-A: device_position_current (UPSERT 快照) ===
    try:
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS device_position_current (
                device_id          INTEGER PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE,
                project_id         INTEGER,
                ts                 TIMESTAMPTZ NOT NULL,
                mode               VARCHAR(16) NOT NULL,
                source             VARCHAR(64) NOT NULL,
                accuracy_m         REAL,
                lng                DOUBLE PRECISION,
                lat                DOUBLE PRECISION,
                area_id            INTEGER REFERENCES areas(id) ON DELETE SET NULL,
                floor_id           INTEGER REFERENCES floors(id) ON DELETE SET NULL,
                indoor_x           REAL,
                indoor_y           REAL,
                nearest_beacon_id  INTEGER REFERENCES devices(id) ON DELETE SET NULL,
                algo_metadata      JSONB,
                last_update_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
                is_stale           BOOLEAN NOT NULL DEFAULT false
            )
        """))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_area ON device_position_current (project_id, area_id)"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_floor ON device_position_current (project_id, floor_id)"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_mode ON device_position_current (project_id, mode)"))
        db.session.commit()
        print('[migrate] LOC-A device_position_current ready')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-A device_position_current skipped: {e}')

    # === LOC-A: device_positions_ts (Timescale hypertable) ===
    try:
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS device_positions_ts (
                ts                 TIMESTAMPTZ NOT NULL,
                device_id          INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
                project_id         INTEGER,
                mode               VARCHAR(16) NOT NULL,
                source             VARCHAR(64) NOT NULL,
                accuracy_m         REAL,
                lng                DOUBLE PRECISION,
                lat                DOUBLE PRECISION,
                area_id            INTEGER REFERENCES areas(id) ON DELETE SET NULL,
                floor_id           INTEGER REFERENCES floors(id) ON DELETE SET NULL,
                indoor_x           REAL,
                indoor_y           REAL,
                nearest_beacon_id  INTEGER REFERENCES devices(id) ON DELETE SET NULL,
                algo_metadata      JSONB
            )
        """))
        db.session.execute(text(
            "SELECT create_hypertable('device_positions_ts', 'ts', "
            "chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE)"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpts_device_ts ON device_positions_ts (device_id, ts DESC)"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpts_project_ts ON device_positions_ts (project_id, ts DESC)"))
        try:
            db.session.execute(text("SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days')"))
        except Exception:
            pass    # already exists
        db.session.commit()
        print('[migrate] LOC-A device_positions_ts hypertable ready')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-A device_positions_ts skipped: {e}')

    # === LOC-A: location_rules / location_calibrations / floor_zones ===
    try:
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS location_rules (
                id           SERIAL PRIMARY KEY,
                scope        VARCHAR(32) NOT NULL,
                key          VARCHAR(64),
                name         VARCHAR(128),
                parameters   JSONB NOT NULL,
                is_active    BOOLEAN NOT NULL DEFAULT true,
                updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_by   INTEGER REFERENCES users(id) ON DELETE SET NULL
            )
        """))
        # 部分唯一索引: 仅 active 行唯一 (允许 soft-deleted 同 scope/key 历史行)
        db.session.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_location_rules_scope_key "
            "ON location_rules (scope, key) WHERE is_active"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_location_rules_scope ON location_rules (scope)"))

        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS location_calibrations (
                id           SERIAL PRIMARY KEY,
                floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
                x_m          REAL NOT NULL,
                y_m          REAL NOT NULL,
                rssi_vector  JSONB NOT NULL,
                sampled_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
                sampled_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
                status       VARCHAR(16) NOT NULL DEFAULT 'active',
                notes        TEXT
            )
        """))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_lc_floor_xy ON location_calibrations (floor_id, x_m, y_m)"))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_lc_floor_status ON location_calibrations (floor_id, status)"))

        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS floor_zones (
                id           SERIAL PRIMARY KEY,
                floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
                name         VARCHAR(128),
                polygon      JSONB NOT NULL,
                scene_key    VARCHAR(64) NOT NULL,
                override_n   REAL,
                created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_fz_floor ON floor_zones (floor_id)"))
        db.session.commit()
        print('[migrate] LOC-A location_rules/calibrations/zones ready')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-A config tables skipped: {e}')

    # === LOC-A: location_rules 默认种子 (幂等) ===
    try:
        import json
        from app.positioning.engine.rules.defaults import (
            GLOBAL_PARAMS_DEFAULTS, SCENE_DEFAULTS, WALL_DEFAULTS,
            BEACON_DEFAULTS, COVERAGE_THRESHOLDS_DEFAULT, KPI_PARAMS_DEFAULTS,
        )

        def _seed_singleton(scope, name, params):
            db.session.execute(text("""
                INSERT INTO location_rules (scope, key, name, parameters, is_active, updated_at)
                SELECT :scope, 'singleton', :name, CAST(:params AS JSONB), true, now()
                WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope=:scope AND key='singleton')
            """), {'scope': scope, 'name': name, 'params': json.dumps(params)})

        def _seed_list_item(scope, key, name, params):
            db.session.execute(text("""
                INSERT INTO location_rules (scope, key, name, parameters, is_active, updated_at)
                SELECT :scope, :key, :name, CAST(:params AS JSONB), true, now()
                WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope=:scope AND key=:key AND is_active)
            """), {'scope': scope, 'key': key, 'name': name, 'params': json.dumps(params)})

        _seed_singleton('global', '全局参数', GLOBAL_PARAMS_DEFAULTS)
        for s in SCENE_DEFAULTS:
            _seed_list_item('scene', s['key'], s['name'],
                            {'name': s['name'], 'n': s['n'], 'description': s['description']})
        for w in WALL_DEFAULTS:
            _seed_list_item('wall', w['key'], w['name'],
                            {'name': w['name'], 'extra_db': w['extra_db'], 'color': w['color']})
        for b in BEACON_DEFAULTS:
            _seed_list_item('beacon_default', b['key'], b['name'], b['parameters'])
        _seed_singleton('coverage', '覆盖判定阈值', COVERAGE_THRESHOLDS_DEFAULT)
        _seed_singleton('kpi', '业务 KPI', KPI_PARAMS_DEFAULTS)
        db.session.commit()
        print('[migrate] LOC-A location_rules seeds inserted')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-A location_rules seeds skipped: {e}')

    # LOC-B (Spec B): terminal_sessions — PNR2100 登录会话归属
    try:
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS terminal_sessions (
                id SERIAL PRIMARY KEY,
                sn VARCHAR(64) NOT NULL,
                device_id INTEGER NOT NULL REFERENCES devices(id),
                personnel_id INTEGER REFERENCES personnel(id),
                token VARCHAR(128),
                login_at TIMESTAMP DEFAULT now(),
                logout_at TIMESTAMP,
                last_seen_at TIMESTAMP DEFAULT now(),
                status VARCHAR(16) DEFAULT 'active'
            )"""))
        db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_terminal_sessions_sn ON terminal_sessions(sn)"))
        db.session.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_terminal_sessions_active_device "
            "ON terminal_sessions(device_id) WHERE logout_at IS NULL"))
        db.session.commit()
        print('[migrate] LOC-B terminal_sessions ready')
    except Exception as e:
        db.session.rollback()
        print(f'[migrate] LOC-B terminal_sessions skipped: {e}')

    # LOC-C (Spec B): Personnel 终端登录凭证列
    db.session.execute(text("ALTER TABLE personnel ADD COLUMN IF NOT EXISTS terminal_username VARCHAR(64)"))
    db.session.execute(text("ALTER TABLE personnel ADD COLUMN IF NOT EXISTS terminal_password_hash VARCHAR(256)"))
    db.session.execute(text(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_personnel_terminal_username "
        "ON personnel(terminal_username) WHERE terminal_username IS NOT NULL AND deleted_at IS NULL"))
    db.session.commit()


# ──────────────────────────────────────────────────────────────────────────
# G-027 (2026-05-19): 健康度调度器装载
# ──────────────────────────────────────────────────────────────────────────
# Why: health_calculator / parameter_alarm_service 在线 (代码 OK), 但从未被周期触发,
#      health_score_history hypertable 0 行. 通过 APScheduler 每 5 分钟跑一次,
#      把 project / system 分数固化到 hypertable, 大屏 + 趋势图都能读时序.
#
# 多 worker 防重: fcntl 文件锁 (Linux). Windows 无 fcntl 时 fallback 单进程 always-on.
# 当前 gunicorn workers=1, 锁开销 ~0, 但保留以备未来扩 worker.

_SCHEDULER_LOCK_FH = None
_SCHEDULER_LOCK_PATH = '/tmp/netflex-scheduler.lock'


def _acquire_scheduler_lock():
    """fcntl 抢锁; 抢到 = 该进程跑 scheduler. Windows / 无 fcntl 时 always True (dev)."""
    global _SCHEDULER_LOCK_FH
    try:
        import fcntl
    except ImportError:
        # Windows 本地开发 — 没 fcntl, 直接通过 (单进程跑无锁也无害)
        return True
    try:
        fh = open(_SCHEDULER_LOCK_PATH, 'w')
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        import os as _os
        fh.write(f'{_os.getpid()}\n')
        fh.flush()
        _SCHEDULER_LOCK_FH = fh
        import atexit as _atexit
        _atexit.register(_release_scheduler_lock)
        return True
    except (BlockingIOError, OSError):
        return False


def _release_scheduler_lock():
    global _SCHEDULER_LOCK_FH
    if _SCHEDULER_LOCK_FH is not None:
        try:
            import fcntl as _fcntl
            _fcntl.flock(_SCHEDULER_LOCK_FH.fileno(), _fcntl.LOCK_UN)
            _SCHEDULER_LOCK_FH.close()
        except Exception:
            pass
        _SCHEDULER_LOCK_FH = None


def _maybe_start_scheduler(app):
    """抢到锁的进程: add jobs + start scheduler. 否则静默跳过."""
    if not _acquire_scheduler_lock():
        app.logger.info('[scheduler] another instance holds the lock — skip')
        return

    from app.extensions import scheduler
    if scheduler.running:
        # 多次 create_app (Flask debug reload) — 保留运行中的实例
        app.logger.info('[scheduler] already running (pid=%s)', os.getpid())
        return

    def _job_health_score_all():
        """每 5 分钟: 遍历未删 project → compute_project_score → 写 health_score_history."""
        import logging
        from datetime import datetime
        from app.services.health_calculator import compute_project_score
        from app.models.org import Project
        from app.models.health import HealthScoreHistory

        logger = logging.getLogger('app.scheduler.health_score')
        with app.app_context():
            try:
                now = datetime.utcnow()
                projects = Project.query.filter(Project.deleted_at.is_(None)).all()
                n_rows = 0
                for p in projects:
                    try:
                        res = compute_project_score(p.id)
                    except Exception as e:
                        logger.error('project %s compute failed: %s', p.id, e)
                        db.session.rollback()
                        continue
                    p_score = res.get('score')
                    if p_score is not None:
                        db.session.add(HealthScoreHistory(
                            ts=now,
                            scope_type='project',
                            scope_id=p.id,
                            score=p_score,
                            rule_set_version=1,
                            breakdown={
                                'grade': res.get('grade'),
                                'system_count': len(res.get('systems', [])),
                            },
                            denoise_enabled=True,  # G-031 B.3
                        ))
                        n_rows += 1
                    for s in (res.get('systems') or []):
                        if s.get('score') is None or not s.get('system_id'):
                            continue
                        db.session.add(HealthScoreHistory(
                            ts=now,
                            scope_type='system',
                            scope_id=s['system_id'],
                            score=s['score'],
                            rule_set_version=1,
                            breakdown={
                                'system_name': s.get('system_name'),
                                'aggregated_count': s.get('aggregated_count'),
                                'grade': s.get('grade'),
                            },
                            denoise_enabled=True,  # G-031 B.3
                        ))
                        n_rows += 1
                db.session.commit()
                logger.info('health_score job: %d rows written for %d projects', n_rows, len(projects))
            except Exception as e:
                logger.exception('health_score job failed: %s', e)
                try:
                    db.session.rollback()
                except Exception:
                    pass

    scheduler.add_job(
        _job_health_score_all,
        'interval', minutes=5,
        id='health_score_all_projects',
        replace_existing=True,
        misfire_grace_time=120,
        next_run_time=__import__('datetime').datetime.utcnow() + __import__('datetime').timedelta(seconds=30),
    )

    # G-031 B.2 (2026-05-20): 维护窗口结束反抑 (每 1 分钟扫)
    def _job_release_expired_maintenance():
        """找 maintenance 窗口刚过期的规则, 把这些规则横占的 active 告警恢复可见."""
        import logging
        from datetime import datetime, timedelta
        from app.models import Alarm
        from app.models.alarm_noise import AlarmMaintenanceWindow, AlarmNoiseRule
        logger = logging.getLogger('app.scheduler.noise_release')
        with app.app_context():
            try:
                now = datetime.utcnow()
                # 找局展 5 分钟内刚过期的 window (避免重复处理已经处理过的)
                from sqlalchemy import and_
                expired = db.session.query(AlarmMaintenanceWindow).filter(
                    AlarmMaintenanceWindow.end_at < now,
                    AlarmMaintenanceWindow.end_at > now - timedelta(minutes=5),
                ).all()
                released = 0
                for w in expired:
                    # 对应规则抑制的 active 告警横占处理 -> 恢复可见
                    n = db.session.query(Alarm).filter(
                        Alarm.suppressed_by == w.rule_id,
                        Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
                    ).update({
                        'suppressed_by': None,
                        'suppressed_reason': None,
                        'suppressed_at': None,
                        'affects_health': True,
                        'correlation_root': None,
                    }, synchronize_session=False)
                    released += n
                if released > 0:
                    db.session.commit()
                    logger.info('[scheduler] G-031 noise_release: window-expired %d alarms restored', released)
                else:
                    db.session.commit()
            except Exception as e:
                logger.exception('noise_release job failed: %s', e)
                try:
                    db.session.rollback()
                except Exception:
                    pass

    scheduler.add_job(
        _job_release_expired_maintenance,
        'interval', minutes=1,
        id='g031_noise_window_release',
        replace_existing=True,
        misfire_grace_time=60,
        next_run_time=__import__('datetime').datetime.utcnow() + __import__('datetime').timedelta(seconds=20),
    )

    # RTP 定位分布 (2026-05-29): 每 5 分钟采样区域人员在线数
    from app.jobs.presence_snapshot import job_snapshot_area_presence
    scheduler.add_job(
        lambda: job_snapshot_area_presence(app),
        'interval', minutes=5,
        id='rtp_presence_snapshot',
        replace_existing=True,
        misfire_grace_time=60,
        next_run_time=__import__('datetime').datetime.utcnow() + __import__('datetime').timedelta(seconds=15),
    )

    scheduler.start()
    import atexit as _atexit
    _atexit.register(lambda: scheduler.shutdown(wait=False))
    app.logger.info('[scheduler] G-027 health_score job armed (interval=5min, first run in ~30s)')
