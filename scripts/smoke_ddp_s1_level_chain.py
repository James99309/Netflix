#!/usr/bin/env python3
"""DDP-S1 smoke: level chain 端到端验证."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.alarm import Alarm, AlarmCode
from app.models.device import Device
from app.models.driver import DriverAlarmCode
from app.routes.alarms import _resolve_alarm_metadata


def assert_eq(actual, expected, label):
    if actual == expected:
        print(f'  PASS  {label}: {actual!r}')
        return True
    print(f'  FAIL  {label}: expected {expected!r}, got {actual!r}')
    return False


def main():
    app = create_app()
    with app.app_context():
        results = []
        dev = Device.query.filter(Device.deleted_at.is_(None)).first()
        if not dev:
            print('NO DEVICES, abort')
            return 2

        code = AlarmCode.query.filter_by(code='5').first()
        meta = _resolve_alarm_metadata(dev.id, '5', code, driver_version_id=None)
        results.append(assert_eq(len(meta), 4, 'T1.1 _resolve 返 4 元组'))

        recent = Alarm.query.order_by(Alarm.created_at.desc()).limit(20).all()
        non_medium = sum(1 for a in recent if a.severity_at_create and a.severity_at_create != 'medium')
        results.append(non_medium > 0 or len(recent) == 0)
        print(f'  T2 近告警 level 非 medium 占比: {non_medium}/{len(recent)}')

        a = recent[0] if recent else None
        if a:
            d = a.to_dict()
            results.append(assert_eq(d.get('level'), a.severity_at_create or 'medium', 'T3 to_dict level == severity_at_create'))

        mapped_dac = DriverAlarmCode.query.filter(
            DriverAlarmCode.standard_code.isnot(None)
        ).limit(10).all()
        for d in mapped_dac:
            ac = AlarmCode.query.filter_by(code=d.standard_code).first()
            if ac:
                results.append(assert_eq(d.level, ac.level, f'T4 dac id={d.id} level 继承 ac.level'))

        ok = sum(1 for r in results if r is True or r is None)
        fail = sum(1 for r in results if r is False)
        print(f'\n== 总计 {ok} PASS / {fail} FAIL ==')
        return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
