"""2+3 B3: 参数告警触发服务.

trigger_parameter_alarms_for_project(project_id) — 扫描该项目, 对照 telemetry 实测值,
按 alarm_rule_template_items (trigger_type=parameter) 落告警 (含 2 层去重).

去重:
  L1 同参数自身: 同 device + alarm_type=alarm_code 已有活跃告警 → 跳
  L2 绑定事件: bound_event_code 不空, 同 device + alarm_type=bound_event_code 已有活跃 → 跳

阈值判断:
  threshold = {alarm_min: X, alarm_max: Y}
  val < alarm_min  → 过下限触发
  val > alarm_max  → 过上限触发
  任一非空都生效; 双向触发需两个都填.

返回 dict(triggered, deduped, skipped).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Optional

from app.extensions import db
from app.models.alarm import Alarm, AlarmRuleTemplateItem
from app.models.device import Device
from app.models.org import System
from app.services.telemetry_store import get_telemetry_store


ACTIVE_STATUSES = ('triggered', 'acknowledged', 'processing')


def _crosses_threshold(val, threshold):
    if not isinstance(threshold, dict):
        return False
    amin = threshold.get('alarm_min')
    amax = threshold.get('alarm_max')
    if amin is not None and val < amin:
        return True
    if amax is not None and val > amax:
        return True
    return False


def trigger_parameter_alarms_for_project(project_id: int) -> Dict[str, int]:
    """扫该项目, 触发参数告警 (带去重). 返回统计.

    DDP-S4 (2026-05-27): 内部改用 trigger_for_device_metric 单点函数, 接口兼容.
    重构后 deduped 计数合并入 skipped (单点函数内部去重决策不暴露). dict shape
    保留 3 个 key (triggered/deduped/skipped) 让 admin endpoint 不破.
    """
    triggered = deduped = skipped = 0
    store = get_telemetry_store()

    systems = System.query.filter(
        System.project_id == project_id,
        System.deleted_at.is_(None),
        System.alarm_template_id.isnot(None),
    ).all()

    for sys in systems:
        param_items = AlarmRuleTemplateItem.query.filter(
            AlarmRuleTemplateItem.template_id == sys.alarm_template_id,
            AlarmRuleTemplateItem.trigger_type == 'parameter',
            AlarmRuleTemplateItem.enabled.is_(True),
        ).all()
        if not param_items:
            continue

        devices = Device.query.filter(
            Device.system_id == sys.id,
            Device.deleted_at.is_(None),
        ).all()
        if not devices:
            continue

        for dev in devices:
            metrics = {it.alarm_code for it in param_items
                       if it.product_type_id == dev.device_type_id}
            for metric in metrics:
                latest = store.latest(dev.id, metric)
                if not latest:
                    skipped += 1
                    continue
                _, val = latest
                if val is None:
                    skipped += 1
                    continue

                n = trigger_for_device_metric(
                    dev.id, metric, val,
                    project_id=project_id, system_id=sys.id,
                )
                if n > 0:
                    triggered += n
                else:
                    skipped += 1

    return {'triggered': triggered, 'deduped': deduped, 'skipped': skipped}


def trigger_for_device_metric(
    device_id: int,
    metric: str,
    value: float,
    *,
    project_id: Optional[int] = None,
    system_id: Optional[int] = None,
) -> int:
    """DDP-S4 (2026-05-27): 单 (device, metric, value) 评估触发参数告警.

    用于 telemetry 写入路径即时触发 (devices.py:1370 路径). 一次调用 = 一组
    (device, metric, value) 当前值. 找匹配的 AlarmRuleTemplateItem (按
    device.system.alarm_template_id + product_type_id + alarm_code 锚定),
    对每条独立做阈值评估 + 2 层去重, 落 alarm 后调 noise_engine.apply_to_alarm.

    Args:
        device_id: 设备 id (Device.id).
        metric: telemetry metric code, 对应 AlarmRuleTemplateItem.alarm_code.
        value: telemetry 当前值 (已转 float).
        project_id / system_id: 若调用方已知则传, 否则函数内反查.

    Returns:
        本次触发的 alarm 数 (通常 0-1, 上下限分两条规则时可能 0-2).
    """
    dev = Device.query.get(device_id)
    if dev is None or dev.deleted_at is not None:
        return 0

    pid = project_id if project_id is not None else dev.project_id
    sid = system_id if system_id is not None else dev.system_id
    if pid is None or sid is None or dev.device_type_id is None:
        return 0

    sys = System.query.filter(
        System.id == sid,
        System.deleted_at.is_(None),
        System.alarm_template_id.isnot(None),
    ).first()
    if sys is None:
        return 0

    items = AlarmRuleTemplateItem.query.filter(
        AlarmRuleTemplateItem.template_id == sys.alarm_template_id,
        AlarmRuleTemplateItem.product_type_id == dev.device_type_id,
        AlarmRuleTemplateItem.alarm_code == metric,
        AlarmRuleTemplateItem.trigger_type == 'parameter',
        AlarmRuleTemplateItem.enabled.is_(True),
    ).all()
    if not items:
        return 0

    triggered = 0
    for rule in items:
        if not _crosses_threshold(value, rule.threshold):
            continue

        exist_self = Alarm.query.filter(
            Alarm.device_id == device_id,
            Alarm.alarm_type == rule.alarm_code,
            Alarm.status.in_(ACTIVE_STATUSES),
        ).first()
        if exist_self:
            continue

        if rule.bound_event_code:
            exist_event = Alarm.query.filter(
                Alarm.device_id == device_id,
                Alarm.alarm_type == rule.bound_event_code,
                Alarm.status.in_(ACTIVE_STATUSES),
            ).first()
            if exist_event:
                continue

        _resolved_level = rule.level or 'medium'
        alarm = Alarm(
            project_id=pid,
            device_id=device_id,
            system_id=sid,
            alarm_type=rule.alarm_code,
            alarm_name=f'参数告警: {rule.alarm_code}={value}',
            category=rule.category or 'fault',
            severity_at_create=_resolved_level,
            status='triggered',
            alarm_times=1,
            created_at=datetime.now(timezone.utc),
        )
        db.session.add(alarm)
        db.session.flush()

        try:
            from app.services.noise_engine import apply_to_alarm as _g031_apply
            _g031_apply(alarm)
        except Exception:
            pass

        triggered += 1

    if triggered > 0:
        db.session.commit()

    return triggered
