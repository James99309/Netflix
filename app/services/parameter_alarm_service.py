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
from typing import Dict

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
    """扫该项目, 触发参数告警 (带去重). 返回统计."""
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
            rules = [it for it in param_items if it.product_type_id == dev.device_type_id]
            for rule in rules:
                latest = store.latest(dev.id, rule.alarm_code)
                if not latest:
                    skipped += 1
                    continue
                _, val = latest
                if val is None:
                    skipped += 1
                    continue

                if not _crosses_threshold(val, rule.threshold):
                    skipped += 1
                    continue

                # L1 自身去重
                exist_self = Alarm.query.filter(
                    Alarm.device_id == dev.id,
                    Alarm.alarm_type == rule.alarm_code,
                    Alarm.status.in_(ACTIVE_STATUSES),
                ).first()
                if exist_self:
                    deduped += 1
                    continue

                # L2 绑定事件去重
                if rule.bound_event_code:
                    exist_event = Alarm.query.filter(
                        Alarm.device_id == dev.id,
                        Alarm.alarm_type == rule.bound_event_code,
                        Alarm.status.in_(ACTIVE_STATUSES),
                    ).first()
                    if exist_event:
                        deduped += 1
                        continue

                # 落告警
                _resolved_level = rule.level or 'medium'
                alarm = Alarm(
                    project_id=project_id,
                    device_id=dev.id,
                    system_id=sys.id,
                    alarm_type=rule.alarm_code,
                    alarm_name=f'参数告警: {rule.alarm_code}={val}',
                    category=rule.category or 'fault',
                    severity_at_create=_resolved_level,
                    status='triggered',
                    alarm_times=1,
                    created_at=datetime.now(timezone.utc),
                )
                db.session.add(alarm)
                db.session.flush()
                # G-031 A.4: noise engine (局部 import 避循环)
                try:
                    from app.services.noise_engine import apply_to_alarm as _g031_apply
                    _g031_apply(alarm)
                except Exception as _e:
                    pass
                triggered += 1

    if triggered > 0:
        db.session.commit()

    return {'triggered': triggered, 'deduped': deduped, 'skipped': skipped}
