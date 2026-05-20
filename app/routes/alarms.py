import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import text

from app.extensions import db
from app.models import Alarm, AlarmCode, AlarmEvent, Device, User  # G-031 A.2
from app.models.alarm import AlarmRuleTemplateItem
from app.models.device import ProductType
from app.models.org import System
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from app.utils.notification import notify_admins
from app.services.sse_hub import hub  # Sprint 3 F
from app.utils.timezone_helper import (project_now, utc_naive_to_local_hour_bucket, utc_naive_to_local_day_bucket)  # Sprint -1

bp = Blueprint('alarms', __name__)
logger = logging.getLogger(__name__)


def _snapshot_location(alarm, device_id):
    dev = Device.query.get(device_id)
    if not dev:
        return
    alarm.area_id = dev.area_id
    alarm.floor_id = dev.floor_id
    alarm.location_desc = dev.location
    alarm.position_lng = dev.position_lng
    alarm.position_lat = dev.position_lat


# G-027 (2026-05-19): 告警入库 helper.
# G-028 (2026-05-19) 修订: driver_version_id 反查优先 active driver_target (实际部署),
#                          template_item lookup 按 driver_version_id 颗粒度.
def _resolve_driver_version_id_for_device(device_id):
    """device → 实际生效的 driver_version_id (NULL = 反查不到).

    优先级:
      1. device → system → 该 system 关联网关 (service_accounts) → active driver_target →
         applied_version_id, 且 driver_version.device_models 含 product_type.model (Tier 1)
      2. fallback: product_type.driver_version_id (字典级配置, 可能 stale, Tier 2)
    """
    if not device_id:
        return None
    dev = Device.query.get(device_id)
    if not dev or not dev.device_type_id:
        return None
    pt = ProductType.query.get(dev.device_type_id)
    pt_model = pt.model if pt else None

    # Tier 1: 实际部署反查
    if dev.system_id and pt_model:
        row = db.session.execute(text("""
            SELECT dv.id
              FROM service_accounts sa
              JOIN driver_targets dt ON dt.edge_sa_id = sa.id
                                    AND dt.is_active = true
                                    AND dt.deleted_at IS NULL
              JOIN driver_versions dv ON dv.id = COALESCE(dt.applied_version_id, dt.version_id)
                                     AND dv.deleted_at IS NULL
             WHERE sa.system_id = :sid
               AND sa.deleted_at IS NULL
               AND dv.device_models::jsonb ? :model
             LIMIT 1
        """).bindparams(sid=dev.system_id, model=pt_model)).fetchone()
        if row:
            return row[0]

    # Tier 2: 字典级 fallback (老语义)
    return pt.driver_version_id if pt else None


def _resolve_alarm_metadata(device_id, alarm_type, code, driver_version_id=None):
    """解析 alarm 入库时 (category, alarm_name).

    优先级 (G-028 修订 — template_item 按 driver_version_id 颗粒度):
      1. AlarmRuleTemplateItem (device → system.alarm_template_id → driver_version_id+alarm_code → event)
      2. driver_alarm_codes (按驱动版本独立字典, admin 在字典 UI 给该 alarm_code 打的 category)
      3. AlarmCode 全局字典 (跨驱动通用 fallback)
      4. 默认: category='fault', name=alarm_type 原码
    """
    from app.models.driver import DriverAlarmCode
    dev = Device.query.get(device_id) if device_id else None
    if dev and dev.system_id and driver_version_id:
        sys = System.query.get(dev.system_id)
        if sys and sys.alarm_template_id:
            it = AlarmRuleTemplateItem.query.filter_by(
                template_id=sys.alarm_template_id,
                driver_version_id=driver_version_id,
                alarm_code=alarm_type,
                trigger_type='event',
            ).first()
            if it:
                return (
                    it.category or 'fault',
                    code.name if code else alarm_type,
                )
    # G-027: 驱动版本字典 (按 driver_version_id+code 反查 driver_alarm_codes)
    if driver_version_id:
        dac = DriverAlarmCode.query.filter_by(
            driver_version_id=driver_version_id, code=alarm_type,
        ).first()
        if dac:
            return (
                dac.category or (code.category if code else None) or 'fault',
                dac.name or (code.name if code else alarm_type),
            )
    if code:
        return (code.category or 'fault', code.name)
    return ('fault', alarm_type)


# ── Alarm list / detail / stats ──────────────────────────────────────

@bp.route('/api/alarms', methods=['GET'])
@login_required
def list_alarms():
    q = Alarm.query

    project_id = request.args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Alarm.project_id == project_id)
    q = apply_project_scope(q, Alarm.project_id)

    real_time = request.args.get('real_time') in ('1', 'true')
    if real_time:
        q = q.filter(Alarm.status.in_(['pending', 'processing']))
    elif request.args.get('status'):
        statuses = [s for s in request.args['status'].split(',') if s]
        if statuses:
            q = q.filter(Alarm.status.in_(statuses))

    if request.args.get('alarm_type'):
        q = q.filter(Alarm.alarm_type == request.args['alarm_type'])
    if request.args.get('device_id'):
        q = q.filter(Alarm.device_id == int(request.args['device_id']))

    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    area_id = request.args.get('area_id', type=int)
    if area_id is not None:
        q = q.filter(Alarm.area_id == area_id)
    if request.args.get('system_id'):
        q = q.filter(Alarm.system_id == int(request.args['system_id']))

    sn = request.args.get('sn')
    device_type = request.args.get('device_type')
    if sn or device_type:
        sub = Device.query.filter(Device.deleted_at.is_(None))
        if sn:
            sub = sub.filter(Device.name == sn)
        if device_type:
            sub = sub.filter(Device.device_type == device_type)
        ids = [d.id for d in sub.all()]
        q = q.filter(Alarm.device_id.in_(ids)) if ids else q.filter(db.false())

    if request.args.get('since'):
        q = q.filter(Alarm.created_at >= request.args['since'])
    if request.args.get('until'):
        q = q.filter(Alarm.created_at <= request.args['until'])

    # G-031 C.3: 抑制过滤
    suppress = request.args.get('suppress')
    if suppress == 'hidden':
        q = q.filter(Alarm.suppressed_by.is_(None))
    elif suppress == 'only':
        q = q.filter(Alarm.suppressed_by.isnot(None))

    page = max(int(request.args.get('page', 1)), 1)
    page_size = min(max(int(request.args.get('page_size', 20)), 1), 200)
    total = q.count()
    alarms = q.order_by(Alarm.created_at.desc()) \
               .offset((page - 1) * page_size) \
               .limit(page_size) \
               .all()

    device_ids = {a.device_id for a in alarms if a.device_id}
    user_ids = {a.handled_by for a in alarms if a.handled_by}
    alarm_types = {a.alarm_type for a in alarms if a.alarm_type}

    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(device_ids)).all()} if device_ids else {}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    code_map = {c.code: c for c in AlarmCode.query.filter(AlarmCode.code.in_(alarm_types)).all()} if alarm_types else {}

    return jsonify({
        'items': [a.to_dict(device_map, user_map, code_map) for a in alarms],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


@bp.route('/api/alarms/<int:aid>', methods=['GET'])
@login_required
def get_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    device_map = {alarm.device_id: Device.query.get(alarm.device_id)} if alarm.device_id else {}
    user_map = {alarm.handled_by: User.query.get(alarm.handled_by)} if alarm.handled_by else {}
    code = AlarmCode.query.filter_by(code=alarm.alarm_type).first()
    code_map = {alarm.alarm_type: code} if code else {}
    # Drop None values so tests don't explode on missing FKs
    device_map = {k: v for k, v in device_map.items() if v is not None}
    user_map = {k: v for k, v in user_map.items() if v is not None}
    return jsonify(alarm.to_dict(device_map, user_map, code_map))


@bp.route('/api/alarms/stats', methods=['GET'])
@login_required
def alarm_stats():
    now = datetime.now(timezone.utc)
    project_id = request.args.get('project_id', type=int)
    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    area_id = request.args.get('area_id', type=int)

    base_q = Alarm.query
    if project_id is not None:
        base_q = base_q.filter(Alarm.project_id == project_id)
    if area_id is not None:
        base_q = base_q.filter(Alarm.area_id == area_id)
    base_q = apply_project_scope(base_q, Alarm.project_id)

    rows = db.session.query(Alarm.status, db.func.count(Alarm.id))
    if project_id is not None:
        rows = rows.filter(Alarm.project_id == project_id)
    if area_id is not None:
        rows = rows.filter(Alarm.area_id == area_id)
    rows = apply_project_scope(rows, Alarm.project_id)
    rows = rows.group_by(Alarm.status).all()
    status_counts = {s: n for s, n in rows}

    since_24h = now - timedelta(hours=24)
    last_24h = base_q.filter(Alarm.created_at >= since_24h).count()

    # Device health: online+no_pending=healthy / offline=offline / has_pending=alarm
    dev_q = Device.query.filter(Device.deleted_at.is_(None))
    if project_id is not None:
        dev_q = dev_q.filter(Device.project_id == project_id)
    if area_id is not None:
        dev_q = dev_q.filter(Device.area_id == area_id)
    dev_q = apply_project_scope(dev_q, Device.project_id)
    devices_all = dev_q.all()
    pending_device_ids = {
        row[0] for row in db.session.query(Alarm.device_id)
            .filter(Alarm.status.in_(['pending', 'processing']))
            .distinct().all()
        if row[0]
    }
    dev_healthy = dev_offline = dev_alarm = 0
    for d in devices_all:
        if d.id in pending_device_ids:
            dev_alarm += 1
        elif (d.status or 'offline') == 'offline':
            dev_offline += 1
        else:
            dev_healthy += 1

    # Sprint -1 (overview module timezone refactor 2026-05-10):
    #   Alarm.created_at is stored naive UTC. Buckets use project timezone.
    local_now = project_now()  # aware in project tz

    # 24 hourly buckets in project tz (index 0 = 23h ago, index 23 = current hour)
    hour_start_local = local_now.replace(minute=0, second=0, microsecond=0)
    since_24h_local = hour_start_local - timedelta(hours=23)
    since_24h_utc_naive = since_24h_local.astimezone(timezone.utc).replace(tzinfo=None)
    hour_start_naive = hour_start_local.replace(tzinfo=None)
    trend_24h = [0] * 24
    rows_24 = base_q.filter(Alarm.created_at >= since_24h_utc_naive).all()
    for a in rows_24:
        created_h_local = utc_naive_to_local_hour_bucket(a.created_at)
        delta_h = int((hour_start_naive - created_h_local).total_seconds() // 3600)
        idx = 23 - delta_h
        if 0 <= idx < 24:
            trend_24h[idx] += 1

    # 7 daily buckets in project tz (index 0 = 6d ago, index 6 = today)
    day_start_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    since_7d_local = day_start_local - timedelta(days=6)
    since_7d_utc_naive = since_7d_local.astimezone(timezone.utc).replace(tzinfo=None)
    day_start_naive = day_start_local.replace(tzinfo=None)
    trend_7d = [0] * 7
    rows_7 = base_q.filter(Alarm.created_at >= since_7d_utc_naive).all()
    for a in rows_7:
        created_d_local = utc_naive_to_local_day_bucket(a.created_at)
        delta_d = (day_start_naive - created_d_local).days
        idx = 6 - delta_d
        if 0 <= idx < 7:
            trend_7d[idx] += 1

    return jsonify({
        'pending': status_counts.get('pending', 0),
        'handled': status_counts.get('handled', 0),
        'last_24h': last_24h,
        'devices': {
            'total': len(devices_all),
            'healthy': dev_healthy,
            'offline': dev_offline,
            'alarm': dev_alarm,
        },
        'trend_24h': trend_24h,
        'trend_7d': trend_7d,
    })


# ── Alarm code dictionary ────────────────────────────────────────────

@bp.route('/api/alarm-codes', methods=['GET'])
@role_required('admin', 'service', 'operator', 'edge_gateway')
def list_alarm_codes():
    codes = AlarmCode.query.order_by(AlarmCode.id.asc()).all()
    return jsonify([c.to_dict() for c in codes])


# G-030 (2026-05-20): /api/alarm-rules GET/PUT 已删 (旧 AlarmRule 扁平结构, G-028 重构后 0 调用,
#                      AlarmRuleTemplate + AlarmRuleTemplateItem 替代)


# ── Batch report (edge gateway / test injection) ─────────────────────

@bp.route('/api/alarms/batch', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def batch_report_alarms():
    """Replicates NetFlex.old DriveConnectServiceImpl dedup logic.

    Payload:
      {
        "events": [
          {
            "device_code": "HYG-001",  // 优先 (跨系统业务主键, 边缘/驱动用这个)
            "device_id": 123,          // 兼容: 若传了 device_code 则忽略
            "system_id": 1,            // optional, default 0
            "alarm_type": "21",
            "alarm_value": 1,          // 1=出现, 0=恢复
            "occurred_at": "...",      // optional, server records created_at=now()
            "extra": {...}             // optional, unused MVP
          }
        ]
      }
    """
    data = request.get_json() or {}
    events = data.get('events') or []
    if not events:
        return jsonify({'error': '缺少 events'}), 400
    # G-027: edge 透传告警归属 (driver_name), 平台仅记日志, driver_version_id 自己反查
    payload_driver_name = data.get('driver_name')
    if payload_driver_name:
        logger.info('batch_report_alarms from driver=%s events=%d',
                    payload_driver_name, len(events))

    code_map = {c.code: c for c in AlarmCode.query.all()}
    # 批量解析 device_code -> id (一次 IN 查询,避免 N+1)
    codes_in_batch = {
        ev['device_code'] for ev in events
        if ev.get('device_code') and not ev.get('device_id')
    }
    code_to_id = {}
    if codes_in_batch:
        code_to_id = {
            d.device_code: d.id
            for d in Device.query.filter(
                Device.device_code.in_(codes_in_batch),
                Device.deleted_at.is_(None),
            ).all()
        }

    result = {'inserted': 0, 'updated': 0, 'cleared': 0, 'ignored': []}

    for ev in events:
        device_id = ev.get('device_id')
        if not device_id and ev.get('device_code'):
            device_id = code_to_id.get(ev['device_code'])
        alarm_type = str(ev.get('alarm_type') or '')
        try:
            alarm_value = int(ev.get('alarm_value', 1))
        except (TypeError, ValueError):
            alarm_value = 1

        # G-027: 放宽校验 — 仅 device_id/alarm_type 为空才 ignore;
        # alarm_type 不在 alarm_codes 字典也软入库 (驱动迭代时新码不丢).
        if not device_id or not alarm_type:
            result['ignored'].append(ev)
            continue
        code = code_map.get(alarm_type)
        if code is None:
            logger.warning('unknown alarm_code %r from edge — soft-insert (device_id=%s)',
                           alarm_type, device_id)

        existing = Alarm.query.filter_by(
            device_id=device_id, alarm_type=alarm_type, status='pending'
        ).first()

        if alarm_value == 1 and existing is None:
            # G-027: 入库时填 category (3 层 fallback: template → driver_alarm_codes → 全局字典 → fault)
            #         + driver_version_id (device → product_type 反查)
            driver_version_id = _resolve_driver_version_id_for_device(device_id)
            alarm_category, alarm_name = _resolve_alarm_metadata(
                device_id, alarm_type, code, driver_version_id,
            )

            alarm = Alarm(
                device_id=device_id,
                system_id=ev.get('system_id', 0),
                alarm_type=alarm_type,
                alarm_name=alarm_name,
                alarm_times=1,
                status='pending',
                category=alarm_category,
                driver_version_id=driver_version_id,
            )
            _snapshot_location(alarm, device_id)
            db.session.add(alarm)
            db.session.flush()
            # G-031 A.4: noise engine -> suppressed_by/_reason/_at/affects_health/correlation_root
            try:
                from app.services.noise_engine import apply_to_alarm as _g031_apply
                _g031_apply(alarm)
            except Exception as _e:
                logger.warning('G-031 noise_engine apply failed (alarm=%s): %s', alarm.id, _e)
            # G-031 A.2: event-stream occurred
            db.session.add(AlarmEvent(
                alarm_id=alarm.id,
                device_id=device_id,
                alarm_code=alarm_type,
                event_type='occurred',
                occurred_at=alarm.created_at or datetime.now(timezone.utc),
            ))
            dev = Device.query.get(device_id)
            dev_name = dev.name if dev else f'设备{device_id}'
            notify_admins('alarm', f'新告警：{alarm_name}',
                          f'设备「{dev_name}」触发{alarm_name}',
                          ref_type='alarm', ref_id=alarm.id)
            result['inserted'] += 1
            try:
                pid = (dev.project_id if dev else None)
                if pid:
                    hub.publish(pid, 'alarm.new', {
                        'id': alarm.id,
                        'device_id': device_id,
                        'device_name': dev_name,
                        'alarm_type': alarm_type,
                        'alarm_name': alarm_name,
                        'category': alarm_category,
                        'created_at': alarm.created_at.isoformat() if alarm.created_at else None,
                    })
            except Exception:
                pass

        elif alarm_value == 1 and existing is not None:
            existing.alarm_times += 1
            existing.updated_at = datetime.now(timezone.utc)
            result['updated'] += 1

        elif alarm_value == 0 and existing is not None:
            existing.status = 'handled'
            existing.handle_note = '设备上报恢复'
            existing.updated_at = datetime.now(timezone.utc)
            # G-031 A.2: event-stream cleared
            db.session.add(AlarmEvent(
                alarm_id=existing.id,
                device_id=device_id,
                alarm_code=alarm_type,
                event_type='cleared',
                occurred_at=datetime.now(timezone.utc),
            ))
            result['cleared'] += 1

        else:
            # alarm_value=0 with no active alarm → ignore (matches legacy behavior)
            result['ignored'].append(ev)

    db.session.commit()
    return jsonify(result)


# ── Manual handle ────────────────────────────────────────────────────

@bp.route('/api/alarms/<int:aid>/handle', methods=['POST'])
@login_required
def handle_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    if alarm.status == 'handled':
        return jsonify({'error': '告警已处理'}), 409

    data = request.get_json() or {}
    target = data.get('status', 'handled')
    if target not in ('processing', 'handled'):
        return jsonify({'error': 'status 必须是 processing 或 handled'}), 400

    uid = int(get_jwt_identity())
    alarm.status = target
    alarm.handled_by = uid
    if target == 'handled':
        alarm.handled_at = datetime.now(timezone.utc)
        alarm.handle_note = data.get('note', '')
        # G-031 A.2: event-stream handled
        db.session.add(AlarmEvent(
            alarm_id=alarm.id,
            device_id=alarm.device_id,
            alarm_code=alarm.alarm_type,
            event_type='handled',
            occurred_at=alarm.handled_at,
        ))
    else:
        # claim: mark who is processing, keep handled_at empty until closed
        alarm.handle_note = data.get('note', '') or alarm.handle_note
    db.session.commit()
    try:
        from app.models.device import Device as _Dev
        _dev = _Dev.query.get(alarm.device_id)
        _pid = _dev.project_id if _dev else None
        if _pid:
            hub.publish(_pid, 'alarm.handled', {
                'id': alarm.id,
                'device_id': alarm.device_id,
                'status': alarm.status,
            })
    except Exception:
        pass
    return jsonify(alarm.to_dict())


# G-030: /api/alarm-rules PUT 已删 (见上方注释)
