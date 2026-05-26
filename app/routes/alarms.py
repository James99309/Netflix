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
    """解析 alarm 入库时 (level, category, alarm_name, standard_code).
    DDP-S1 (2026-05-26): level 加入返回, 4 层 chain — template_item.level → dac.level → code.level → 'medium'.

    优先级 (G-028 修订 — template_item 按 driver_version_id 颗粒度):
      1. AlarmRuleTemplateItem (device → system.alarm_template_id → driver_version_id+alarm_code → event)
      2. driver_alarm_codes (按驱动版本独立字典)
      3. AlarmCode 全局字典 (跨驱动通用 fallback)
      4. 默认: category='fault', name=alarm_type 原码, standard_code=None

    standard_code (2026-05-22): 跨驱动统计切片用. 1/2 路径走 driver_alarm_codes.standard_code,
    3 路径用 alarm_codes.code 本身, 4 路径为 None.

    category 同源 (2026-05-22): 已映射 standard_code 时, 优先取 alarm_codes (平台标准码) 的 category,
    让 "源头从告警规则归一到平台标准码" — 跟 codes-for-version 端点的 level_default 同语义.
    """
    from app.models.driver import DriverAlarmCode
    from app.models.alarm import AlarmCode
    dac = None
    if driver_version_id:
        dac = DriverAlarmCode.query.filter_by(
            driver_version_id=driver_version_id, code=alarm_type,
        ).first()

    # 已映射时反查 alarm_codes (平台标准码) 作为优先类别源
    std_ac = None
    if dac and dac.standard_code:
        std_ac = AlarmCode.query.filter_by(code=dac.standard_code).first()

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
                    it.level or (dac.level if dac else None) or (code.level if code else None) or 'medium',
                    it.category or 'fault',
                    code.name if code else alarm_type,
                    dac.standard_code if dac else None,
                )
    if dac:
        return (
            dac.level or (std_ac.level if std_ac else None) or (code.level if code else None) or 'medium',
            (std_ac.category if std_ac else None) or dac.category or (code.category if code else None) or 'fault',
            dac.name or (code.name if code else alarm_type),
            dac.standard_code,
        )
    if code:
        return (code.level or 'medium', code.category or 'fault', code.name, code.code)
    return ('medium', 'fault', alarm_type, None)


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
        q = q.filter(Alarm.status.in_(['triggered', 'acknowledged', 'processing']))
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
    # B.5 (v0.6 2026-05-22): system_ids[] 多选过滤 (含 ?system_ids=1,2,3 / ?system_ids[]=1&system_ids[]=2)
    # 兼容老的单选 ?system_id=1
    system_ids_param = request.args.getlist('system_ids[]')
    if not system_ids_param:
        raw = request.args.get('system_ids') or request.args.get('system_id')
        if raw:
            system_ids_param = [s.strip() for s in str(raw).split(',') if s.strip()]
    if system_ids_param:
        try:
            sids = [int(s) for s in system_ids_param]
        except ValueError:
            return jsonify({'error': 'system_ids 必须是整数列表'}), 400
        if sids:
            q = q.filter(Alarm.system_id.in_(sids))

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
    # G-031.1 (2026-05-21): 改按 updated_at desc — dedup 累加的"持续在响"告警浮顶
    alarms = q.order_by(Alarm.updated_at.desc()) \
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
            .filter(Alarm.status.in_(['triggered', 'acknowledged', 'processing']))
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

    # v0.6: 5 态拆分 + 兼容老字段 (pending/handled 仍返回, 但语义改为活跃 / 终态聚合)
    _active_total = (status_counts.get('triggered', 0)
                     + status_counts.get('acknowledged', 0)
                     + status_counts.get('processing', 0))
    _terminal_total = (status_counts.get('resolved', 0)
                       + status_counts.get('closed', 0))
    return jsonify({
        'triggered': status_counts.get('triggered', 0),
        'acknowledged': status_counts.get('acknowledged', 0),
        'processing': status_counts.get('processing', 0),
        'resolved': status_counts.get('resolved', 0),
        'closed': status_counts.get('closed', 0),
        'ignored': status_counts.get('ignored', 0),
        # 老字段兼容 (前端 v0.6 完工后可删)
        'pending': _active_total,
        'handled': _terminal_total,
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


# ── G-031.2 (2026-05-21): 设备告警全景 (管理员视角, 不经过 noise_engine) ──

@bp.route('/api/devices/<int:did>/alarm-summary', methods=['GET'])
@login_required
def device_alarm_summary(did):
    from app.models.driver import DriverAlarmCode

    dev = Device.query.get_or_404(did)
    now = datetime.now(timezone.utc)
    since_param = request.args.get('since')
    since_dt = None
    since_naive = None
    if since_param:
        try:
            s = since_param.replace('Z', '+00:00')
            since_dt = datetime.fromisoformat(s)
            if since_dt.tzinfo is None:
                since_dt = since_dt.replace(tzinfo=timezone.utc)
            since_naive = since_dt.replace(tzinfo=None)
        except ValueError:
            return jsonify({'error': 'invalid since param'}), 400

    # 1) 驱动字典 (该设备的告警码全集) — 复用本文件已有的 driver_version_id 反查
    driver_version_id = _resolve_driver_version_id_for_device(did)
    code_dict = []
    if driver_version_id:
        code_dict = DriverAlarmCode.query.filter_by(
            driver_version_id=driver_version_id,
        ).all()
    code_dict_map = {c.code: c for c in code_dict}

    # 2) alarms 实例 — 全量, 无 since 无 status 过滤 (管理员要看完整时序)
    alarms_all = Alarm.query.filter_by(device_id=did)\
        .order_by(Alarm.created_at.desc()).all()

    # 2.5) v2 (2026-05-24): 批量预加载 handled_by/closed_by 对应 User,
    # 用于 instances[].handled_by_name / closed_by_name
    user_ids = set()
    for _a in alarms_all:
        if _a.handled_by:
            user_ids.add(_a.handled_by)
        if _a.closed_by:
            user_ids.add(_a.closed_by)
    user_map = {}
    if user_ids:
        from app.models.user import User as _User
        for u in _User.query.filter(_User.id.in_(user_ids)).all():
            user_map[u.id] = u

    # 3) alarm_events 事件点 — 按 since 过滤
    events_q = AlarmEvent.query.filter(AlarmEvent.device_id == did)
    if since_dt is not None:
        events_q = events_q.filter(AlarmEvent.occurred_at >= since_dt)
    events_all = events_q.order_by(AlarmEvent.occurred_at.desc()).all()

    # 4) 按 alarm_type / alarm_code 分组
    by_code_instances = {}
    for a in alarms_all:
        by_code_instances.setdefault(a.alarm_type, []).append(a)
    by_code_events = {}
    for e in events_all:
        by_code_events.setdefault(e.alarm_code, []).append(e)

    # 5) 合并组装 — v2 (2026-05-24): 严格锚到驱动字典, 字典外的"野"告警实例
    #    不再混入设备视角 (历史 stray 数据如 driver_version_id=NULL 的旧告警通过
    #    告警中心仍可见, 仅设备详情抽屉隐藏)
    all_codes = set(code_dict_map.keys())

    stats_active = 0
    stats_in_range_total_times = 0
    stats_in_range_event_count = 0
    stats_distinct_codes_ever = 0

    codes_out = []
    for code in sorted(all_codes):
        instances = by_code_instances.get(code, [])
        events = by_code_events.get(code, [])
        dict_entry = code_dict_map.get(code)

        # instances_in_range: 与 [since, now] 区间有交集的实例 (handled_at 在 since 之前的不要)
        if since_naive is not None:
            instances_in_range = [
                a for a in instances
                if (a.handled_at is None) or (a.handled_at >= since_naive)
            ]
        else:
            instances_in_range = instances

        # current_status (v0.6): triggered > acknowledged > processing > recovered > never
        cur_status = 'never'
        cur_alarm_id = None
        for _state in ('triggered', 'acknowledged', 'processing'):
            for a in instances:
                if a.status == _state:
                    cur_status, cur_alarm_id = _state, a.id
                    break
            if cur_status != 'never':
                break
        if cur_status == 'never' and instances:
            cur_status, cur_alarm_id = 'recovered', instances[0].id

        # stats 累加
        if cur_status in ('triggered', 'acknowledged', 'processing'):
            stats_active += 1
        if instances:
            stats_distinct_codes_ever += 1
        stats_in_range_total_times += sum(a.alarm_times for a in instances_in_range)
        stats_in_range_event_count += len(events)

        first_occurred = min((a.created_at for a in instances), default=None)
        last_seen = max(
            ((a.updated_at or a.created_at) for a in instances), default=None
        )

        codes_out.append({
            'code': code,
            'name': (dict_entry.name if dict_entry and dict_entry.name else code),
            'level': (dict_entry.level if dict_entry else None),
            # 2026-05-24: 抽屉告警 tab v2 - 未触发项展开后显示驱动定义说明
            'description': (dict_entry.description if dict_entry else None),
            'driver_version_id': driver_version_id,
            'current_status': cur_status,
            'current_alarm_id': cur_alarm_id,
            'total_times': sum(a.alarm_times for a in instances),
            'first_occurred': first_occurred.isoformat() if first_occurred else None,
            'last_seen': last_seen.isoformat() if last_seen else None,
            'instances': [
                {
                    'alarm_id': a.id,
                    'status': a.status,
                    'start': a.created_at.isoformat() if a.created_at else None,
                    'end': a.handled_at.isoformat() if a.handled_at else None,
                    'alarm_times': a.alarm_times,
                    'handled_by': a.handled_by,
                    'handled_at': a.handled_at.isoformat() if a.handled_at else None,
                    'updated_at': a.updated_at.isoformat() if a.updated_at else None,
                    # v2 新增 8 字段 (2026-05-24 抽屉告警 tab 重设计)
                    'handled_by_name': (
                        (user_map[a.handled_by].realname or user_map[a.handled_by].account)
                        if (a.handled_by and a.handled_by in user_map) else None
                    ),
                    'recovered_at': a.recovered_at.isoformat() if a.recovered_at else None,
                    'recovery_source': a.recovery_source,
                    'closed_at': a.closed_at.isoformat() if a.closed_at else None,
                    'closed_by': a.closed_by,
                    'closed_by_name': (
                        (user_map[a.closed_by].realname or user_map[a.closed_by].account)
                        if (a.closed_by and a.closed_by in user_map) else None
                    ),
                    'handle_note': a.handle_note,
                    'ignore_reason': a.ignore_reason,
                }
                for a in instances_in_range
            ],
            'events': [
                {
                    'type': e.event_type,
                    'at': e.occurred_at.isoformat() if e.occurred_at else None,
                }
                for e in events
            ],
        })

    # 排序: pending/processing 优先, 然后 recovered, 然后 never; 组内按 last_seen 倒序
    _STATUS_RANK = {'triggered': 0, 'acknowledged': 1, 'processing': 2, 'recovered': 3, 'never': 4}
    codes_out.sort(key=lambda c: (
        _STATUS_RANK.get(c['current_status'], 9),
        -(datetime.fromisoformat(c['last_seen']).timestamp() if c['last_seen'] else 0),
    ))

    # 2026-05-24: 近 24h 累计触发次数 (顶部 stats 卡 2 用, 不受 since 参数影响)
    since_24h = now.replace(tzinfo=None) - timedelta(hours=24)
    last_24h_times = sum(
        a.alarm_times for a in alarms_all
        if (a.handled_at is None) or (a.handled_at >= since_24h)
    )

    return jsonify({
        'device_id': did,
        'since': since_dt.isoformat() if since_dt else None,
        'now': now.isoformat(),
        'stats': {
            'active': stats_active,
            'in_range_total_times': stats_in_range_total_times,
            'in_range_event_count': stats_in_range_event_count,
            'distinct_codes_ever': stats_distinct_codes_ever,
            'last_24h_times': last_24h_times,
        },
        'codes': codes_out,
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

        # v0.6 dedup 语义: 只对 'triggered' (新建未处理) 累加 alarm_times.
        # acknowledged/processing 的设备复触发 → 视为新告警另立一条 (unique 索引也只盯 triggered).
        existing = Alarm.query.filter_by(
            device_id=device_id, alarm_type=alarm_type, status='triggered'
        ).first()

        if alarm_value == 1 and existing is None:
            # G-027: 入库时填 category (3 层 fallback: template → driver_alarm_codes → 全局字典 → fault)
            #         + driver_version_id (device → product_type 反查)
            driver_version_id = _resolve_driver_version_id_for_device(device_id)
            alarm_level, alarm_category, alarm_name, alarm_std_code = _resolve_alarm_metadata(
                device_id, alarm_type, code, driver_version_id,
            )

            # G-031.1 (2026-05-21): system_id 反查 — payload 优先, 否则 Device.system_id, 兜底 0
            # 老 bug: 边缘不传 system_id, alarms.system_id=0 导致按系统筛选丢失
            _payload_sid = ev.get('system_id')
            if _payload_sid:
                _resolved_sid = int(_payload_sid)
            else:
                _dev_for_sys = Device.query.get(device_id) if device_id else None
                _resolved_sid = (_dev_for_sys.system_id or 0) if _dev_for_sys else 0

            alarm = Alarm(
                device_id=device_id,
                system_id=_resolved_sid,
                alarm_type=alarm_type,
                alarm_name=alarm_name,
                alarm_times=1,
                status='triggered',
                severity_at_create=alarm_level,
                category=alarm_category,
                driver_version_id=driver_version_id,
                standard_code=alarm_std_code,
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

        elif alarm_value == 0:
            # v0.6: device 恢复要覆盖任意 active 态 (triggered/acknowledged/processing) → resolved
            active = Alarm.query.filter(
                Alarm.device_id == device_id,
                Alarm.alarm_type == alarm_type,
                Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
            ).order_by(Alarm.created_at.desc()).first()
            if active is not None:
                _clear_ts = datetime.now(timezone.utc)
                active.status = 'resolved'
                active.recovered_at = _clear_ts
                active.recovery_source = 'device'
                active.handle_note = '设备上报恢复'
                active.handled_at = _clear_ts
                active.updated_at = _clear_ts
                db.session.add(AlarmEvent(
                    alarm_id=active.id,
                    device_id=device_id,
                    alarm_code=alarm_type,
                    event_type='cleared',
                    occurred_at=_clear_ts,
                ))
                result['cleared'] += 1
            else:
                result['ignored'].append(ev)

        else:
            result['ignored'].append(ev)

    db.session.commit()
    return jsonify(result)


# ── Manual handle ────────────────────────────────────────────────────

@bp.route('/api/alarms/<int:aid>/handle', methods=['POST'])
@login_required
def handle_alarm(aid):
    """v0.6 (2026-05-22): 老接口保留, 映射到新 transition.
    target='processing' → start_processing; target='handled' → resolve.
    新前端用 /api/alarms/:id/{acknowledge,start,resolve,close,ignore}.
    """
    data = request.get_json(silent=True) or {}
    target = data.get('status', 'handled')
    action_map = {'processing': 'start_processing', 'handled': 'resolve'}
    action = action_map.get(target)
    if action is None:
        return jsonify({'error': 'status 必须是 processing 或 handled'}), 400
    return _do_alarm_transition(aid, action)


# G-030: /api/alarm-rules PUT 已删 (见上方注释)


# ── v0.6 告警中心 (S1.B.3/B.4 2026-05-22): 5 态状态机 transition + handle_logs ──
# 状态机: triggered → acknowledged → processing → resolved → closed (+ ignored 旁路)
# 每次 transition 落 alarm_handle_logs 一条 + AlarmEvent + SSE

_TRANSITION_RULES = {
    # action          : (allowed from set,                              to_status)
    'acknowledge'     : ({'triggered'},                                  'acknowledged'),
    'start_processing': ({'triggered', 'acknowledged'},                  'processing'),
    'resolve'         : ({'triggered', 'acknowledged', 'processing'},    'resolved'),
    'close'           : ({'resolved'},                                   'closed'),
    'ignore'          : ({'triggered'},                                  'ignored'),
}


def _apply_alarm_transition(alarm, action, uid, payload):
    """Mutate alarm + insert handle_log + AlarmEvent. Returns (ok, err, http_code)."""
    from app.models.alarm_handle_log import AlarmHandleLog

    rule = _TRANSITION_RULES.get(action)
    if rule is None:
        return False, f'unknown action {action}', 400
    allowed_from, to_status = rule
    if alarm.status not in allowed_from:
        return False, f'当前状态 {alarm.status} 不允许执行 {action}', 409

    now = datetime.now(timezone.utc)
    from_status = alarm.status
    note = (payload.get('note') or '').strip() or None

    alarm.status = to_status
    alarm.updated_at = now

    if action == 'acknowledge':
        alarm.handled_by = uid
        if note:
            alarm.handle_note = note
    elif action == 'start_processing':
        if alarm.handled_by is None:
            alarm.handled_by = uid
        if note:
            alarm.handle_note = note
    elif action == 'resolve':
        alarm.handled_by = uid
        alarm.handled_at = now
        alarm.recovered_at = now
        alarm.recovery_source = 'manual'
        if note:
            alarm.handle_note = note
    elif action == 'close':
        alarm.closed_at = now
        alarm.closed_by = uid
        if note:
            alarm.handle_note = (alarm.handle_note + '\n' + note) if alarm.handle_note else note
    elif action == 'ignore':
        reason = (payload.get('reason') or '').strip()
        if not reason:
            return False, 'ignore 必须提供 reason', 400
        alarm.ignore_reason = reason
        alarm.handled_by = uid
        alarm.handled_at = now

    db.session.add(AlarmHandleLog(
        alarm_id=alarm.id,
        user_id=uid,
        action=action,
        from_status=from_status,
        to_status=to_status,
        comment=note,
        extra=payload.get('extra'),
    ))

    event_type = 'cleared' if action == 'resolve' else 'handled'
    db.session.add(AlarmEvent(
        alarm_id=alarm.id,
        device_id=alarm.device_id,
        alarm_code=alarm.alarm_type,
        event_type=event_type,
        occurred_at=now,
    ))

    return True, None, 200


def _publish_alarm_transition(alarm, action):
    try:
        dev = Device.query.get(alarm.device_id) if alarm.device_id else None
        pid = dev.project_id if dev else None
        if pid:
            hub.publish(pid, 'alarm.transition', {
                'id': alarm.id,
                'device_id': alarm.device_id,
                'action': action,
                'status': alarm.status,
            })
    except Exception:
        pass


def _do_alarm_transition(aid, action):
    alarm = Alarm.query.get_or_404(aid)
    uid = int(get_jwt_identity())
    payload = request.get_json(silent=True) or {}
    ok, err, code = _apply_alarm_transition(alarm, action, uid, payload)
    if not ok:
        return jsonify({'error': err}), code
    db.session.commit()
    _publish_alarm_transition(alarm, action)
    return jsonify(alarm.to_dict())


@bp.route('/api/alarms/<int:aid>/acknowledge', methods=['POST'])
@login_required
def alarm_acknowledge(aid):
    return _do_alarm_transition(aid, 'acknowledge')


@bp.route('/api/alarms/<int:aid>/start', methods=['POST'])
@login_required
def alarm_start(aid):
    return _do_alarm_transition(aid, 'start_processing')


@bp.route('/api/alarms/<int:aid>/resolve', methods=['POST'])
@login_required
def alarm_resolve(aid):
    return _do_alarm_transition(aid, 'resolve')


@bp.route('/api/alarms/<int:aid>/close', methods=['POST'])
@login_required
def alarm_close(aid):
    return _do_alarm_transition(aid, 'close')


@bp.route('/api/alarms/<int:aid>/ignore', methods=['POST'])
@login_required
def alarm_ignore(aid):
    return _do_alarm_transition(aid, 'ignore')


# B.4: 告警处理流水查询 (审计 + MTTA/MTTR 统计 + 详情页时间线)
@bp.route('/api/alarms/<int:aid>/handle_logs', methods=['GET'])
@login_required
def list_alarm_handle_logs(aid):
    from app.models.alarm_handle_log import AlarmHandleLog
    Alarm.query.get_or_404(aid)
    logs = AlarmHandleLog.query.filter_by(alarm_id=aid)\
        .order_by(AlarmHandleLog.created_at.asc()).all()
    uids = {l.user_id for l in logs if l.user_id}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(uids)).all()} if uids else {}
    return jsonify([l.to_dict(user_map) for l in logs])
