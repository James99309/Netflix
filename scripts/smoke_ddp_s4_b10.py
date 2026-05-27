#!/usr/bin/env python3
"""DDP-S4 smoke: B10 参数告警即时触发.

Run: docker exec netflex-app python /app/scripts/smoke_ddp_s4_b10.py

测试:
- T1 trigger_for_device_metric 单点函数可导入
- T2 device 不存在 → return 0
- T3 metric 不在 AlarmRuleTemplateItem → return 0
- T4 阈值未过 → return 0
- T5 阈值过 + 无已活跃 → return 1 (触发)
- T6 阈值过 + 同 alarm_type 已活跃 (L1) → return 0
- T7 bound_event_code 已活跃 (L2) → return 0
- T8 trigger_parameter_alarms_for_project 接口 shape 兼容
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.alarm import Alarm, AlarmRuleTemplateItem
from app.models.device import Device
from app.models.org import System
from app.services.parameter_alarm_service import (
    trigger_for_device_metric,
    trigger_parameter_alarms_for_project,
)

app = create_app()


def assert_(cond, label, detail=''):
    mark = 'PASS' if cond else 'FAIL'
    print(f'  {mark}  {label}' + (f' -- {detail}' if detail else ''))
    return cond


def find_test_device_with_param_rule():
    """找一个 device 满足: system.alarm_template_id 非空 + 存在 product_type_id 匹配 parameter item."""
    items = (AlarmRuleTemplateItem.query
             .filter(AlarmRuleTemplateItem.trigger_type == 'parameter',
                     AlarmRuleTemplateItem.enabled.is_(True))
             .all())
    if not items:
        return None, None
    pt_ids = {it.product_type_id for it in items if it.product_type_id}
    template_ids = {it.template_id for it in items}
    systems = (System.query
               .filter(System.alarm_template_id.in_(template_ids),
                       System.deleted_at.is_(None))
               .all())
    sys_ids = {s.id for s in systems}
    dev = (Device.query
           .filter(Device.system_id.in_(sys_ids),
                   Device.device_type_id.in_(pt_ids),
                   Device.deleted_at.is_(None))
           .first())
    if not dev:
        return None, None
    sys = next((s for s in systems if s.id == dev.system_id), None)
    if not sys:
        return None, None
    # 找该 (device, system.template) 对应的第一个 parameter item with valid threshold
    for it in items:
        if (it.product_type_id == dev.device_type_id
                and it.template_id == sys.alarm_template_id
                and isinstance(it.threshold, dict)
                and (it.threshold.get('alarm_min') is not None
                     or it.threshold.get('alarm_max') is not None)):
            return dev, it
    return None, None


def cleanup_alarms(device_id, alarm_types):
    """把指定 (device, alarm_type) 的活跃告警标 closed, 准备干净环境."""
    (Alarm.query
     .filter(Alarm.device_id == device_id,
             Alarm.alarm_type.in_(alarm_types),
             Alarm.status.in_(('triggered', 'acknowledged', 'processing')))
     .update({'status': 'closed'}, synchronize_session=False))
    db.session.commit()


def main():
    with app.app_context():
        results = []

        # T1
        results.append(assert_(callable(trigger_for_device_metric),
                               'T1 trigger_for_device_metric callable'))

        # T2
        n = trigger_for_device_metric(999999999, 'fake_metric', 100.0)
        results.append(assert_(n == 0, 'T2 nonexistent device returns 0', f'n={n}'))

        # T3 metric 不在任何 item
        any_dev = Device.query.filter(Device.deleted_at.is_(None)).first()
        if any_dev:
            n = trigger_for_device_metric(any_dev.id, 'NONEXISTENT_METRIC_XYZ_123', 999.0)
            results.append(assert_(n == 0, 'T3 unknown metric returns 0', f'n={n}'))

        # T4-T7 需要真实 (device, item) 组合
        dev, item = find_test_device_with_param_rule()
        if not dev or not item:
            print('  SKIP T4-T7: no device+parameter rule combo for test')
        else:
            print(f'  test device={dev.id} metric={item.alarm_code} threshold={item.threshold}')
            cleanup_types = [item.alarm_code]
            if item.bound_event_code:
                cleanup_types.append(item.bound_event_code)
            cleanup_alarms(dev.id, cleanup_types)

            thresh = item.threshold or {}
            amin = thresh.get('alarm_min')
            amax = thresh.get('alarm_max')

            # T4 阈值内
            if amin is not None and amax is not None:
                safe_val = (amin + amax) / 2
            elif amin is not None:
                safe_val = amin + 1
            else:
                safe_val = amax - 1
            n = trigger_for_device_metric(dev.id, item.alarm_code, safe_val)
            results.append(assert_(n == 0, 'T4 below threshold returns 0',
                                   f'n={n} val={safe_val}'))

            # T5 阈值过
            if amax is not None:
                bad_val = amax + 1000
            else:
                bad_val = amin - 1000
            n = trigger_for_device_metric(dev.id, item.alarm_code, bad_val)
            results.append(assert_(n >= 1, 'T5 above threshold returns >=1',
                                   f'n={n} val={bad_val}'))

            # T6 L1 去重 (前一步已留下 triggered alarm)
            n2 = trigger_for_device_metric(dev.id, item.alarm_code, bad_val)
            results.append(assert_(n2 == 0, 'T6 L1 dedup returns 0', f'n2={n2}'))

            # T7 L2 去重
            if item.bound_event_code:
                cleanup_alarms(dev.id, cleanup_types)
                # 插一条 bound_event_code 活跃告警
                db.session.add(Alarm(
                    project_id=dev.project_id,
                    device_id=dev.id,
                    system_id=dev.system_id,
                    alarm_type=item.bound_event_code,
                    alarm_name='smoke L2 dedup setup',
                    status='triggered',
                    severity_at_create='medium',
                    alarm_times=1,
                ))
                db.session.commit()
                n3 = trigger_for_device_metric(dev.id, item.alarm_code, bad_val)
                results.append(assert_(n3 == 0, 'T7 L2 dedup (bound_event_code) returns 0',
                                       f'n3={n3}'))
                cleanup_alarms(dev.id, cleanup_types)
            else:
                print('  SKIP T7: rule has no bound_event_code')

            # 清理 final
            cleanup_alarms(dev.id, cleanup_types)

        # T8 接口 shape
        result = trigger_parameter_alarms_for_project(1)
        expected_keys = {'triggered', 'deduped', 'skipped'}
        results.append(assert_(set(result.keys()) == expected_keys,
                               'T8 trigger_parameter_alarms_for_project shape',
                               f'keys={sorted(result.keys())}'))

        passed = sum(results)
        total = len(results)
        print(f'\n=== {passed}/{total} PASS ===')
        return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
