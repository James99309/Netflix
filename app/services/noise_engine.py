"""G-031 (2026-05-20): 告警降噪引擎.

业务流:
  batch_report_alarms / parameter_alarm_service 决定 insert 新 Alarm 的瞬间 →
  evaluate(alarm) → (rule_id, reason) or (None, None)
  调用方按返回值填 alarm.suppressed_by / suppressed_reason / suppressed_at +
  affects_health (按 rule.exclude_from_health 反值).

6 类规则 (按 priority 升序取首条命中):
  flapping     近 window_sec 内同 (device, code) 的 alarm_events 翻转 >= flip_threshold
  storm        近 window_sec 同 (system, code) 已入库 >= count_threshold (首条放行)
  maintenance  当前时间命中 alarm_maintenance_windows 且 scope 覆盖
  silence      scope 覆盖 + 当前在 daily_window 或 absolute_until 之内
  correlation  device.parent_id 不空 且父设备有 [rule.alarm_codes 命名] 内的 active 告警
  rate_limit   alarm.alarm_times >= count_threshold (V1 此规则在 evaluate 内不命中,
               留给推送层读 push_suppressed; A.3 占位, V1.1 与推送通道对接)

R5 reactor:
  reevaluate_for_rule(rule_id) — 规则 create/edit/delete/enable/disable 后异步触发
  重跑 active (triggered/acknowledged/processing) 告警的判定, diff 后 UPDATE alarms 表.
"""
import logging
import threading
from datetime import datetime, timezone

from sqlalchemy import and_, or_

from app.extensions import db
from app.models import Alarm, AlarmEvent
from app.models.alarm_noise import AlarmNoiseRule, AlarmMaintenanceWindow
from app.models.device import Device

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# 规则缓存 (10s TTL)
# ──────────────────────────────────────────────────────────────────────
_RULES_CACHE = {'rules': None, 'ts': 0.0}
_CACHE_TTL_SEC = 10
_CACHE_LOCK = threading.Lock()


def _get_active_rules():
    """返回所有 enabled + not deleted 的降噪规则, 按 priority 升序排列.

    10s 内缓存. 多线程安全 (内部加锁).
    """
    import time
    now_ts = time.monotonic()
    with _CACHE_LOCK:
        if _RULES_CACHE['rules'] is None or (now_ts - _RULES_CACHE['ts']) > _CACHE_TTL_SEC:
            rules = AlarmNoiseRule.query.filter(
                AlarmNoiseRule.enabled.is_(True),
                AlarmNoiseRule.deleted_at.is_(None),
            ).order_by(AlarmNoiseRule.priority.asc(),
                       AlarmNoiseRule.id.asc()).all()
            _RULES_CACHE['rules'] = rules
            _RULES_CACHE['ts'] = now_ts
        return _RULES_CACHE['rules']


def invalidate_cache():
    """规则变更后调用, 让下次 _get_active_rules 强制重新查询."""
    with _CACHE_LOCK:
        _RULES_CACHE['rules'] = None
        _RULES_CACHE['ts'] = 0.0


# ──────────────────────────────────────────────────────────────────────
# 公共匹配辅助
# ──────────────────────────────────────────────────────────────────────
def _scope_matches(alarm, rule, device_cache=None):
    """rule.scope_type 是否覆盖该 alarm.

    device_cache: dict[device_id -> Device] (可选, 批量场景避免 N+1)
    """
    if rule.scope_type == 'global':
        return True
    if rule.scope_type == 'project':
        dev = (device_cache or {}).get(alarm.device_id) or Device.query.get(alarm.device_id)
        return bool(dev and dev.project_id == rule.scope_id)
    if rule.scope_type == 'system':
        return alarm.system_id == rule.scope_id
    if rule.scope_type == 'device':
        return alarm.device_id == rule.scope_id
    return False


def _codes_match(alarm, rule):
    """rule.alarm_codes 是否覆盖该 alarm.alarm_type.

    rule.alarm_codes 为空或 None = 全部 (除 correlation 在 evaluate 入口已经
    强制 alarm_codes 非空, 这里假设 None 是 V1 通配).
    """
    codes = rule.alarm_codes or []
    if not codes:
        return True
    return alarm.alarm_type in codes


def _driver_version_matches(alarm, rule):
    """rule.driver_version_id 留空 = 全部."""
    if rule.driver_version_id is None:
        return True
    return alarm.driver_version_id == rule.driver_version_id


# ──────────────────────────────────────────────────────────────────────
# 6 类规则判定
# ──────────────────────────────────────────────────────────────────────
def _eval_flapping(alarm, rule, now):
    """近 window_sec 内同 (device, code) 的 alarm_events 翻转 >= flip_threshold."""
    params = rule.params or {}
    window_sec = int(params.get('window_sec', 600))
    threshold = int(params.get('flip_threshold', 3))
    if window_sec <= 0 or threshold <= 0:
        return False

    from datetime import timedelta
    since = now - timedelta(seconds=window_sec)

    events = db.session.query(AlarmEvent.event_type).filter(
        AlarmEvent.device_id == alarm.device_id,
        AlarmEvent.alarm_code == alarm.alarm_type,
        AlarmEvent.occurred_at >= since,
    ).order_by(AlarmEvent.occurred_at.asc()).all()

    # 数 occurred <-> cleared 翻转次数
    flips = 0
    prev = None
    for (et,) in events:
        if prev is not None and et != prev:
            flips += 1
        prev = et
    return flips >= threshold


def _eval_storm(alarm, rule, now):
    """近 window_sec 同 (system, code) 已入库 >= count_threshold (首条放行)."""
    params = rule.params or {}
    window_sec = int(params.get('window_sec', 60))
    threshold = int(params.get('count_threshold', 10))
    if window_sec <= 0 or threshold <= 0:
        return False

    from datetime import timedelta
    since = now - timedelta(seconds=window_sec)

    cnt = db.session.query(Alarm.id).filter(
        Alarm.system_id == alarm.system_id,
        Alarm.alarm_type == alarm.alarm_type,
        Alarm.created_at >= since,
    ).count()
    # 当前 candidate alarm 尚未插入, 已经在 alarms 表的是历史的. 阈值意义: 已经看到 K 条后再来的就抑制.
    return cnt >= threshold


def _eval_maintenance(alarm, rule, now):
    """当前时间命中 alarm_maintenance_windows 且 scope 覆盖."""
    w = db.session.query(AlarmMaintenanceWindow.id).filter(
        AlarmMaintenanceWindow.rule_id == rule.id,
        AlarmMaintenanceWindow.start_at <= now,
        AlarmMaintenanceWindow.end_at >= now,
    ).first()
    return w is not None


def _eval_silence(alarm, rule, now):
    """daily_window (HH:MM-HH:MM) 或 absolute_until 控制."""
    params = rule.params or {}
    absolute_until = params.get('absolute_until')
    if absolute_until:
        try:
            until = datetime.fromisoformat(absolute_until.replace('Z', '+00:00'))
            if until.tzinfo is None:
                until = until.replace(tzinfo=timezone.utc)
            return now <= until
        except (ValueError, AttributeError):
            return False

    daily_start = params.get('daily_start')  # 'HH:MM'
    daily_end = params.get('daily_end')      # 'HH:MM'
    if not daily_start or not daily_end:
        return False
    try:
        sh, sm = [int(x) for x in daily_start.split(':')]
        eh, em = [int(x) for x in daily_end.split(':')]
    except (ValueError, AttributeError):
        return False
    cur_min = now.hour * 60 + now.minute
    s_min = sh * 60 + sm
    e_min = eh * 60 + em
    if s_min <= e_min:
        # 同日窗口 (e.g. 02:00-06:00)
        return s_min <= cur_min < e_min
    # 跨午夜 (e.g. 22:00-06:00)
    return cur_min >= s_min or cur_min < e_min


def _eval_correlation(alarm, rule, now):
    """device.parent_id 不空 + 父设备有 rule.alarm_codes 名单内的 active 告警."""
    codes = rule.alarm_codes or []
    if not codes:
        # correlation 必须显式列 alarm_codes (B.1 校验, A.3 容错)
        return False
    dev = Device.query.get(alarm.device_id)
    if not dev or not getattr(dev, 'parent_id', None):
        return False
    parent_active = db.session.query(Alarm.id).filter(
        Alarm.device_id == dev.parent_id,
        Alarm.alarm_type.in_(codes),
        Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
    ).first()
    return parent_active is not None


def _eval_rate_limit(alarm, rule, now):
    """V1: 入库时不命中, 留给推送层读 alarms.alarm_times >= threshold 决定 push_suppressed.

    A.3 占位返回 False; V1.1 与推送通道对接时, 在 push hook 里读 rule 阈值.
    """
    return False


_EVAL_DISPATCH = {
    'flapping': _eval_flapping,
    'storm': _eval_storm,
    'maintenance': _eval_maintenance,
    'silence': _eval_silence,
    'correlation': _eval_correlation,
    'rate_limit': _eval_rate_limit,
}


# ──────────────────────────────────────────────────────────────────────
# 入口
# ──────────────────────────────────────────────────────────────────────
def evaluate(alarm, *, now=None, device_cache=None):
    """对单条候选 alarm 跑降噪规则, 返回 (rule, reason) 或 (None, None).

    Args:
      alarm: 已填充字段的 Alarm 实例 (尚未 commit 也可, 字段直接读 attr)
      now: 当前时间 (UTC), 测试可注入; 默认 datetime.now(UTC)
      device_cache: 可选 dict[device_id -> Device] 加速批量评估

    Returns:
      (rule, reason): 命中的 AlarmNoiseRule 实例 + reason 字符串, 或 (None, None)
    """
    if alarm is None:
        return (None, None)
    if now is None:
        now = datetime.now(timezone.utc)

    for rule in _get_active_rules():
        if not _scope_matches(alarm, rule, device_cache=device_cache):
            continue
        if not _codes_match(alarm, rule):
            continue
        if not _driver_version_matches(alarm, rule):
            continue
        evaluator = _EVAL_DISPATCH.get(rule.rule_type)
        if not evaluator:
            logger.warning('noise_engine: unknown rule_type %r (rule.id=%s)', rule.rule_type, rule.id)
            continue
        try:
            if evaluator(alarm, rule, now):
                return (rule, rule.rule_type)
        except Exception as e:
            logger.exception('noise_engine eval failed rule=%s alarm=%s: %s',
                             rule.id, getattr(alarm, 'id', None), e)
            continue
    return (None, None)


def apply_to_alarm(alarm, *, now=None, device_cache=None):
    """evaluate + 把结果写到 alarm 字段 (不 commit).

    返回命中的 rule 实例 (或 None).
    调用方在 add(alarm) 后调用, 然后一起 commit.
    """
    rule, reason = evaluate(alarm, now=now, device_cache=device_cache)
    if rule is None:
        # 显式置默认: affects_health=True (G-029 默认), suppressed_*=None
        alarm.suppressed_by = None
        alarm.suppressed_reason = None
        alarm.suppressed_at = None
        alarm.affects_health = True
        return None

    alarm.suppressed_by = rule.id
    alarm.suppressed_reason = reason
    alarm.suppressed_at = now or datetime.now(timezone.utc)
    alarm.affects_health = not bool(rule.exclude_from_health)

    # correlation 单独填 correlation_root
    if reason == 'correlation':
        dev = (device_cache or {}).get(alarm.device_id) or Device.query.get(alarm.device_id)
        if dev and getattr(dev, 'parent_id', None):
            codes = rule.alarm_codes or []
            parent_alarm = Alarm.query.filter(
                Alarm.device_id == dev.parent_id,
                Alarm.alarm_type.in_(codes),
                Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
            ).order_by(Alarm.created_at.asc()).first()
            if parent_alarm:
                alarm.correlation_root = parent_alarm.id
    return rule


# ──────────────────────────────────────────────────────────────────────
# R5 reactor: 规则变更后异步重算 active 告警
# ──────────────────────────────────────────────────────────────────────
def reevaluate_for_rule(rule_id=None):
    """规则 create/edit/delete/enable/disable 后调用 (异步 via scheduler).

    扫所有 active (triggered/acknowledged/processing) 告警, 重跑 evaluate, 把变化写回 alarms.
    historical (resolved/closed/ignored) 告警不动 (R5b 决策).

    Args:
      rule_id: 当前不使用 (扫全量), 保留参数以便未来按规则缩范围

    Returns:
      dict(reevaluated, changed)
    """
    # 重算前清缓存, 让 evaluate 读到最新规则
    invalidate_cache()

    now = datetime.now(timezone.utc)
    active_alarms = Alarm.query.filter(
        Alarm.status.in_(['triggered', 'acknowledged', 'processing'])
    ).all()
    # 预热 device cache
    device_ids = {a.device_id for a in active_alarms if a.device_id}
    device_map = {}
    if device_ids:
        for d in Device.query.filter(Device.id.in_(device_ids)).all():
            device_map[d.id] = d

    changed = 0
    for alarm in active_alarms:
        new_rule, new_reason = evaluate(alarm, now=now, device_cache=device_map)
        old_rule_id = alarm.suppressed_by
        old_reason = alarm.suppressed_reason
        new_rule_id = new_rule.id if new_rule else None
        if (new_rule_id, new_reason) == (old_rule_id, old_reason):
            continue
        if new_rule is None:
            alarm.suppressed_by = None
            alarm.suppressed_reason = None
            alarm.suppressed_at = None
            alarm.affects_health = True
            alarm.correlation_root = None
        else:
            alarm.suppressed_by = new_rule.id
            alarm.suppressed_reason = new_reason
            alarm.suppressed_at = now
            alarm.affects_health = not bool(new_rule.exclude_from_health)
            if new_reason == 'correlation':
                dev = device_map.get(alarm.device_id)
                if dev and getattr(dev, 'parent_id', None):
                    codes = new_rule.alarm_codes or []
                    parent_alarm = Alarm.query.filter(
                        Alarm.device_id == dev.parent_id,
                        Alarm.alarm_type.in_(codes),
                        Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
                    ).order_by(Alarm.created_at.asc()).first()
                    alarm.correlation_root = parent_alarm.id if parent_alarm else None
            else:
                alarm.correlation_root = None
        changed += 1

    if changed > 0:
        db.session.commit()
    logger.info('noise_engine reevaluate: scanned=%d changed=%d', len(active_alarms), changed)
    return {'reevaluated': len(active_alarms), 'changed': changed}
