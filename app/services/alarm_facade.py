"""DDP Sprint 2 — 告警查询 facade.

公开函数全部接受 view_mode 参数:
- view_mode='user' (前台): 默认过滤 suppressed_by IS NULL + affects_health=TRUE
                          + 字典锚定 (alarm_type 必须在 driver_alarm_codes 或 alarm_codes)
- view_mode='admin' (后台): 不过滤, 显示原始全部告警

业务原则: 前台=规则处理后视图 / 后台=管理员原始视角.
spec: ~/.claude/plans/2026-05-26-ddp-sprint2-view-layer-spec.md
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import and_, or_, exists

from app.extensions import db
from app.models.alarm import Alarm, AlarmCode
from app.models.driver import DriverAlarmCode
from app.models.device import Device
from app.models.user import User
from app.utils.data_scope import apply_project_scope

logger = logging.getLogger(__name__)


VIEW_USER = 'user'
VIEW_ADMIN = 'admin'


# === 内部 helper ===

def _in_dict_subquery():
    """B12 字典锚定: alarm_type 必须在驱动字典 (driver_alarm_codes) 或全局字典 (alarm_codes).

    返回 SQL boolean 表达式, 可直接拼到 .filter() 链上.
    性能: 两 EXISTS, 命中 (driver_version_id, code) 和 (code) 索引, 单条增量 <5ms.
    """
    dac_exists = exists().where(and_(
        DriverAlarmCode.driver_version_id == Alarm.driver_version_id,
        DriverAlarmCode.code == Alarm.alarm_type,
    ))
    ac_exists = exists().where(AlarmCode.code == Alarm.alarm_type)
    return or_(dac_exists, ac_exists)


def _apply_user_filters(query):
    """前台 view_mode='user' 的标配过滤. 三条: suppressed/affects_health/字典锚."""
    return (
        query
        .filter(Alarm.suppressed_by.is_(None))
        .filter(Alarm.affects_health.is_(True))
        .filter(_in_dict_subquery())
    )


# === 公开 API ===

def list_alarms(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    real_time: bool = False,
    status: Optional[list] = None,
    system_ids: Optional[list] = None,
    device_id: Optional[int] = None,
    alarm_type: Optional[str] = None,
    sn: Optional[str] = None,
    device_type: Optional[str] = None,
    area_id: Optional[int] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    suppress: Optional[str] = None,  # admin 切片用 'hidden' | 'only', 仅 view_mode='admin' 生效
    hours: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """统一告警列表分页查询.

    Args:
        project_id: 项目 id (None=不限).
        view_mode: 'user' (前台过滤) 或 'admin' (后台原始).
        real_time: True = 仅活跃 (triggered/acknowledged/processing).
        status: 状态列表, 跟 real_time 互斥 (real_time 优先).
        system_ids: 系统 id 列表过滤.
        device_id: 单设备过滤.
        alarm_type: 告警码精确过滤.
        sn / device_type: 子查询 devices 表用.
        area_id: 区域过滤.
        since / until: ISO datetime 字符串, raw filter on created_at.
        suppress: 'hidden'=只看非压制, 'only'=只看压制. 仅 admin 模式生效.
        hours: 时间窗口快捷 (created_at >= now - hours), 跟 since/until 互斥.
        page: 1-based.
        page_size: 1-200.

    Returns:
        {'items': [alarm_dict, ...], 'total': N, 'page': P, 'page_size': S}
    """
    q = Alarm.query

    if project_id is not None:
        q = q.filter(Alarm.project_id == project_id)
    q = apply_project_scope(q, Alarm.project_id)

    if view_mode == VIEW_USER:
        q = _apply_user_filters(q)

    # 状态过滤 (real_time > status)
    if real_time:
        q = q.filter(Alarm.status.in_(['triggered', 'acknowledged', 'processing']))
    elif status:
        q = q.filter(Alarm.status.in_(status))

    if alarm_type:
        q = q.filter(Alarm.alarm_type == alarm_type)
    if device_id is not None:
        q = q.filter(Alarm.device_id == device_id)
    if area_id is not None:
        q = q.filter(Alarm.area_id == area_id)
    if system_ids:
        try:
            sids = [int(s) for s in system_ids]
        except (ValueError, TypeError):
            return {'error': 'system_ids must be int list'}
        if sids:
            q = q.filter(Alarm.system_id.in_(sids))

    # sn / device_type 子查询
    if sn or device_type:
        sub = Device.query.filter(Device.deleted_at.is_(None))
        if sn:
            sub = sub.filter(Device.name == sn)
        if device_type:
            sub = sub.filter(Device.device_type == device_type)
        ids = [d.id for d in sub.all()]
        q = q.filter(Alarm.device_id.in_(ids)) if ids else q.filter(db.false())

    # 时间过滤: hours 优先, since/until 兼容
    if hours is not None:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
        q = q.filter(Alarm.created_at >= cutoff)
    else:
        if since:
            q = q.filter(Alarm.created_at >= since)
        if until:
            q = q.filter(Alarm.created_at <= until)

    # suppress 切片 (仅 admin 生效; user 模式已经默认过滤 suppressed_by IS NULL)
    if view_mode == VIEW_ADMIN and suppress:
        if suppress == 'hidden':
            q = q.filter(Alarm.suppressed_by.is_(None))
        elif suppress == 'only':
            q = q.filter(Alarm.suppressed_by.isnot(None))

    page = max(int(page), 1)
    page_size = min(max(int(page_size), 1), 200)
    total = q.count()
    alarms = (
        q.order_by(Alarm.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # 富化 device_map / user_map / code_map (跟旧 list_alarms 返回形状一致)
    device_ids = {a.device_id for a in alarms if a.device_id}
    user_ids = {a.handled_by for a in alarms if a.handled_by}
    alarm_types = {a.alarm_type for a in alarms if a.alarm_type}
    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(device_ids)).all()} if device_ids else {}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    code_map = {c.code: c for c in AlarmCode.query.filter(AlarmCode.code.in_(alarm_types)).all()} if alarm_types else {}

    return {
        'items': [a.to_dict(device_map, user_map, code_map) for a in alarms],
        'total': total,
        'page': page,
        'page_size': page_size,
    }


# === Analytics (S3) — 待 Analytics ticket 实装 ===
# 待加函数:
#   def mtta_mttr(project_id, hours, by='system|code|operator') -> dict
#   def slice_by_dim(project_id, dim, hours, view_mode='user') -> list
#   def operator_perf(project_id, hours) -> list
# 数据源: alarm_handle_logs (Sprint 1 已落地, 每次状态转移留 log)


# ============================================================================
# Task 2 追加 (Sprint 2)
# ============================================================================

from datetime import datetime as _dt, timedelta as _td, timezone as _tz
from sqlalchemy import func as _sql_func
from app.models.alarm import AlarmEvent
from app.utils.timezone_helper import (
    project_now,
    utc_naive_to_local_hour_bucket,
    utc_naive_to_local_day_bucket,
)


def alarm_stats(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    area_id: Optional[int] = None,
) -> dict:
    """5 态计数 + 24h + 7d 趋势 + 设备健康分布.

    保留 legacy 响应形状 (trend_24h + trend_7d 数组), 跟前端 view 兼容.
    spec §7.3 11 view URL/response shape 不变.
    """
    now = _dt.now(_tz.utc)

    base_q = Alarm.query
    if project_id is not None:
        base_q = base_q.filter(Alarm.project_id == project_id)
    if area_id is not None:
        base_q = base_q.filter(Alarm.area_id == area_id)
    base_q = apply_project_scope(base_q, Alarm.project_id)
    if view_mode == VIEW_USER:
        base_q = _apply_user_filters(base_q)

    status_q = db.session.query(Alarm.status, _sql_func.count(Alarm.id))
    if project_id is not None:
        status_q = status_q.filter(Alarm.project_id == project_id)
    if area_id is not None:
        status_q = status_q.filter(Alarm.area_id == area_id)
    status_q = apply_project_scope(status_q, Alarm.project_id)
    if view_mode == VIEW_USER:
        status_q = _apply_user_filters(status_q)
    status_counts = {s: n for s, n in status_q.group_by(Alarm.status).all()}

    since_24h = now - _td(hours=24)
    last_24h = base_q.filter(Alarm.created_at >= since_24h).count()

    dev_q = Device.query.filter(Device.deleted_at.is_(None))
    if project_id is not None:
        dev_q = dev_q.filter(Device.project_id == project_id)
    if area_id is not None:
        dev_q = dev_q.filter(Device.area_id == area_id)
    dev_q = apply_project_scope(dev_q, Device.project_id)
    devices_all = dev_q.all()

    active_q = db.session.query(Alarm.device_id).filter(
        Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
    )
    if project_id is not None:
        active_q = active_q.filter(Alarm.project_id == project_id)
    if area_id is not None:
        active_q = active_q.filter(Alarm.area_id == area_id)
    active_q = apply_project_scope(active_q, Alarm.project_id)
    if view_mode == VIEW_USER:
        active_q = _apply_user_filters(active_q)
    pending_device_ids = {row[0] for row in active_q.distinct().all() if row[0]}

    dev_healthy = dev_offline = dev_alarm = 0
    for d in devices_all:
        if d.id in pending_device_ids:
            dev_alarm += 1
        elif (d.status or 'offline') == 'offline':
            dev_offline += 1
        else:
            dev_healthy += 1

    local_now = project_now()
    hour_start_local = local_now.replace(minute=0, second=0, microsecond=0)
    since_24h_local = hour_start_local - _td(hours=23)
    since_24h_utc_naive = since_24h_local.astimezone(_tz.utc).replace(tzinfo=None)
    hour_start_naive = hour_start_local.replace(tzinfo=None)
    trend_24h = [0] * 24
    rows_24 = base_q.filter(Alarm.created_at >= since_24h_utc_naive).all()
    for a in rows_24:
        created_h_local = utc_naive_to_local_hour_bucket(a.created_at)
        delta_h = int((hour_start_naive - created_h_local).total_seconds() // 3600)
        idx = 23 - delta_h
        if 0 <= idx < 24:
            trend_24h[idx] += 1

    day_start_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    since_7d_local = day_start_local - _td(days=6)
    since_7d_utc_naive = since_7d_local.astimezone(_tz.utc).replace(tzinfo=None)
    day_start_naive = day_start_local.replace(tzinfo=None)
    trend_7d = [0] * 7
    rows_7 = base_q.filter(Alarm.created_at >= since_7d_utc_naive).all()
    for a in rows_7:
        created_d_local = utc_naive_to_local_day_bucket(a.created_at)
        delta_d = (day_start_naive - created_d_local).days
        idx = 6 - delta_d
        if 0 <= idx < 7:
            trend_7d[idx] += 1

    _active_total = (status_counts.get('triggered', 0)
                     + status_counts.get('acknowledged', 0)
                     + status_counts.get('processing', 0))
    _terminal_total = (status_counts.get('resolved', 0)
                       + status_counts.get('closed', 0))
    return {
        'triggered': status_counts.get('triggered', 0),
        'acknowledged': status_counts.get('acknowledged', 0),
        'processing': status_counts.get('processing', 0),
        'resolved': status_counts.get('resolved', 0),
        'closed': status_counts.get('closed', 0),
        'ignored': status_counts.get('ignored', 0),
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
    }


def top_alarm_devices(
    project_id: int,
    view_mode: str = VIEW_USER,
    *,
    hours: int,
    limit: int = 10,
    area_id: Optional[int] = None,
    system_id: Optional[int] = None,
) -> list:
    """Top N 故障设备 (按告警次数倒序). B13: hours 必传无默认."""
    limit = min(max(1, int(limit)), 20)

    q = (
        db.session.query(
            Alarm.device_id,
            Device.name.label('device_name'),
            _sql_func.count(Alarm.id).label('count'),
            _sql_func.max(Alarm.created_at).label('latest_at'),
        )
        .join(Device, Device.id == Alarm.device_id)
        .filter(
            Device.deleted_at.is_(None),
            Device.project_id == project_id,
        )
    )
    if area_id is not None:
        q = q.filter(Device.area_id == area_id)
    if system_id is not None:
        q = q.filter(Device.system_id == system_id)
    if view_mode == VIEW_USER:
        q = _apply_user_filters(q)
    if hours > 0:
        from_ts = _dt.utcnow() - _td(hours=hours)
        q = q.filter(Alarm.created_at >= from_ts)
    q = apply_project_scope(q, Alarm.project_id)

    rows = (
        q.group_by(Alarm.device_id, Device.name)
        .order_by(_sql_func.count(Alarm.id).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            'device_id': r.device_id,
            'device_name': r.device_name or f'设备 #{r.device_id}',
            'count': int(r.count or 0),
            'latest_at': r.latest_at.isoformat() if r.latest_at else None,
        }
        for r in rows
    ]


def device_alarm_summary(
    device_id: int,
    view_mode: str = VIEW_USER,
    *,
    since: Optional[str] = None,
) -> dict:
    """单设备告警时序 (按 alarm_type 分组).

    Spec §6.2 改造:
    - view_mode='user': 字典锚定 (字典外野告警隐藏) + 过滤 suppressed/affects_health
    - view_mode='admin': 显示所有告警含字典外, 每组加 is_in_dict 字段
    """
    from app.models.user import User

    dev = Device.query.get(device_id)
    if dev is None:
        return {'error': 'device not found', 'device_id': device_id}

    now = _dt.now(_tz.utc)
    since_dt = None
    since_naive = None
    if since:
        try:
            s = since.replace('Z', '+00:00')
            since_dt = _dt.fromisoformat(s)
            if since_dt.tzinfo is None:
                since_dt = since_dt.replace(tzinfo=_tz.utc)
            since_naive = since_dt.replace(tzinfo=None)
        except ValueError:
            return {'error': 'invalid since param'}

    from app.routes.alarms import _resolve_driver_version_id_for_device
    driver_version_id = _resolve_driver_version_id_for_device(device_id)
    code_dict = []
    if driver_version_id:
        code_dict = DriverAlarmCode.query.filter_by(driver_version_id=driver_version_id).all()
    code_dict_map = {c.code: c for c in code_dict}

    alarms_q = Alarm.query.filter_by(device_id=device_id)
    if view_mode == VIEW_USER:
        alarms_q = _apply_user_filters(alarms_q)
    alarms_all = alarms_q.order_by(Alarm.created_at.desc()).all()

    user_ids = set()
    for _a in alarms_all:
        if _a.handled_by:
            user_ids.add(_a.handled_by)
        if _a.closed_by:
            user_ids.add(_a.closed_by)
    user_map = {}
    if user_ids:
        for u in User.query.filter(User.id.in_(user_ids)).all():
            user_map[u.id] = u

    events_q = AlarmEvent.query.filter(AlarmEvent.device_id == device_id)
    if since_dt is not None:
        events_q = events_q.filter(AlarmEvent.occurred_at >= since_dt)
    events_all = events_q.order_by(AlarmEvent.occurred_at.desc()).all()

    by_code_instances = {}
    for a in alarms_all:
        by_code_instances.setdefault(a.alarm_type, []).append(a)
    by_code_events = {}
    for e in events_all:
        by_code_events.setdefault(e.alarm_code, []).append(e)

    if view_mode == VIEW_USER:
        all_codes = sorted(code_dict_map.keys())
    else:
        all_codes = sorted(set(code_dict_map.keys()) | set(by_code_instances.keys()))

    stats_active = 0
    stats_in_range_total_times = 0
    stats_in_range_event_count = 0
    stats_distinct_codes_ever = 0
    codes_out = []
    for code in all_codes:
        instances = by_code_instances.get(code, [])
        events = by_code_events.get(code, [])
        dict_entry = code_dict_map.get(code)
        is_in_dict = dict_entry is not None

        if since_naive is not None:
            instances_in_range = [
                a for a in instances
                if (a.handled_at is None) or (a.handled_at >= since_naive)
            ]
        else:
            instances_in_range = instances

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

        if cur_status in ('triggered', 'acknowledged', 'processing'):
            stats_active += 1
        if instances:
            stats_distinct_codes_ever += 1
        stats_in_range_total_times += sum(a.alarm_times for a in instances_in_range)
        stats_in_range_event_count += len(events)

        first_occurred = min((a.created_at for a in instances), default=None)
        last_seen = max(((a.updated_at or a.created_at) for a in instances), default=None)

        codes_out.append({
            'code': code,
            'name': (dict_entry.name if dict_entry and dict_entry.name else code),
            'level': (dict_entry.level if dict_entry else None),
            'description': (dict_entry.description if dict_entry else None),
            'driver_version_id': driver_version_id,
            'is_in_dict': is_in_dict,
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
                {'type': e.event_type,
                 'at': e.occurred_at.isoformat() if e.occurred_at else None}
                for e in events
            ],
        })

    _STATUS_RANK = {'triggered': 0, 'acknowledged': 1, 'processing': 2,
                    'recovered': 3, 'never': 4}
    codes_out.sort(key=lambda c: (
        _STATUS_RANK.get(c['current_status'], 9),
        -(_dt.fromisoformat(c['last_seen']).timestamp() if c['last_seen'] else 0),
    ))

    since_24h = now.replace(tzinfo=None) - _td(hours=24)
    last_24h_times = sum(
        a.alarm_times for a in alarms_all
        if (a.handled_at is None) or (a.handled_at >= since_24h)
    )

    return {
        'device_id': device_id,
        'since': since_dt.isoformat() if since_dt else None,
        'now': now.isoformat(),
        'view_mode': view_mode,
        'stats': {
            'active': stats_active,
            'in_range_total_times': stats_in_range_total_times,
            'in_range_event_count': stats_in_range_event_count,
            'distinct_codes_ever': stats_distinct_codes_ever,
            'last_24h_times': last_24h_times,
        },
        'codes': codes_out,
    }


_TRANSITION_RULES = {
    'acknowledge':      ({'triggered'},                                  'acknowledged'),
    'start_processing': ({'triggered', 'acknowledged'},                  'processing'),
    'resolve':          ({'triggered', 'acknowledged', 'processing'},    'resolved'),
    'close':            ({'resolved'},                                   'closed'),
    'ignore':           ({'triggered'},                                  'ignored'),
}


def _apply_alarm_transition(alarm, action, uid, payload):
    """Mutate alarm + insert handle_log + AlarmEvent. Returns (ok, err, http_code)."""
    from app.models.alarm_handle_log import AlarmHandleLog

    rule = _TRANSITION_RULES.get(action)
    if rule is None:
        return False, f'unknown action {action}', 400
    allowed_from, to_status = rule
    if alarm.status not in allowed_from:
        return False, f'current state {alarm.status} disallows action {action}', 409

    now = _dt.now(_tz.utc)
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
            alarm.handle_note = (alarm.handle_note + chr(10) + note) if alarm.handle_note else note
    elif action == 'ignore':
        reason = (payload.get('reason') or '').strip()
        if not reason:
            return False, 'ignore requires reason', 400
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
    """SSE publish alarm.transition event."""
    from app.services.sse_hub import hub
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
        logger.exception('publish alarm.transition failed')


def handle_alarm_transition(alarm_id: int, action: str, user_id: int, payload: Optional[dict] = None) -> dict:
    """5 态状态机操作 (facade 公开入口).

    Returns:
        {'ok': True, 'alarm': alarm.to_dict()} or
        {'ok': False, 'error': str, 'http_code': int}
    """
    payload = payload or {}
    alarm = Alarm.query.get(alarm_id)
    if alarm is None:
        return {'ok': False, 'error': 'alarm not found', 'http_code': 404}
    ok, err, code = _apply_alarm_transition(alarm, action, user_id, payload)
    if not ok:
        return {'ok': False, 'error': err, 'http_code': code}
    db.session.commit()
    _publish_alarm_transition(alarm, action)
    return {'ok': True, 'alarm': alarm.to_dict()}
