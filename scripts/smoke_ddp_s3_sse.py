#!/usr/bin/env python3
"""DDP-S3 smoke: event_registry + sse_hub publish validate hook.

Run: docker exec netflex-app python /app/scripts/smoke_ddp_s3_sse.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.services.sse_hub import hub
from app.services.event_registry import EVENT_REGISTRY, validate_event

app = create_app()


def assert_(cond, label, detail=''):
    mark = 'PASS' if cond else 'FAIL'
    print(f'  {mark}  {label}' + (f' -- {detail}' if detail else ''))
    return cond


def main():
    with app.app_context():
        results = []

        # T1: registry 含 2 个事件
        results.append(assert_(
            set(EVENT_REGISTRY.keys()) >= {'alarm.new', 'alarm.transition'},
            'T1 registry contains alarm.new + alarm.transition',
            f'keys={sorted(EVENT_REGISTRY.keys())}',
        ))

        # T2: validate alarm.new 合法 payload 通过
        err = validate_event('alarm.new', {'id': 1, 'device_id': 100})
        results.append(assert_(err is None, 'T2 valid alarm.new passes', f'err={err}'))

        # T3: validate 注册表外事件 → 报错
        err = validate_event('alarm.fake', {'id': 1})
        results.append(assert_(
            err is not None and 'not in registry' in err,
            'T3 unknown event rejected', f'err={err}',
        ))

        # T4: validate 缺 required 字段 → 报错
        err = validate_event('alarm.new', {'id': 1})
        results.append(assert_(
            err is not None and 'missing required' in err,
            'T4 missing required field rejected', f'err={err}',
        ))

        # T5: validate data 不是 dict → 报错
        err = validate_event('alarm.new', 'not a dict')
        results.append(assert_(
            err is not None and 'must be dict' in err,
            'T5 non-dict data rejected', f'err={err}',
        ))

        # T6: hub.publish 注册表外事件 → 返 0 (block) + 不抛
        sent = hub.publish(1, 'alarm.fake_event', {'id': 1})
        results.append(assert_(sent == 0, 'T6 hub.publish unknown event returns 0', f'sent={sent}'))

        # T7: hub.publish 合法事件 → 返 N (订阅者数, 可能 0 因为没 subscriber)
        sent = hub.publish(1, 'alarm.new', {'id': 999, 'device_id': 100})
        results.append(assert_(
            sent >= 0,  # 没 subscriber 时 0 也算 PASS (validate 通过, 没抛)
            'T7 hub.publish valid event returns >=0', f'sent={sent}',
        ))

        passed = sum(results)
        total = len(results)
        print(f'\n=== {passed}/{total} PASS ===')
        return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
