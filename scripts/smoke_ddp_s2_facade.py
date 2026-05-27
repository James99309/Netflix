#!/usr/bin/env python3
"""DDP-S2 smoke: 4 facade 行为对比 (user vs admin) + B5/B12/B13 验收.

Run: docker exec netflex-app python /app/scripts/smoke_ddp_s2_facade.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.alarm import Alarm
from app.models.device import Device
from app.services import alarm_facade, device_facade

app = create_app()


def assert_(cond, label, detail=''):
    mark = 'PASS' if cond else 'FAIL'
    print(f'  {mark}  {label}' + (f' -- {detail}' if detail else ''))
    return cond


def find_test_project_id():
    a = Alarm.query.order_by(Alarm.id.desc()).first()
    return a.project_id if a else None


def find_test_device_id(pid):
    """Find a device that has alarms."""
    row = (
        db.session.query(Alarm.device_id)
        .filter(Alarm.project_id == pid, Alarm.device_id.isnot(None))
        .group_by(Alarm.device_id)
        .order_by(db.func.count(Alarm.id).desc())
        .first()
    )
    return row[0] if row else None


def main():
    with app.app_context():
        results = []
        pid = find_test_project_id()
        if pid is None:
            print('NO ALARMS in DB, smoke abort (need seed data)')
            return 2

        print(f'== smoke project_id={pid} ==')

        # ── T1: admin total >= user total ──
        admin = alarm_facade.list_alarms(pid, view_mode='admin', page_size=500)
        user = alarm_facade.list_alarms(pid, view_mode='user', page_size=500)
        results.append(assert_(
            admin['total'] >= user['total'],
            'T1 admin total >= user total',
            f'admin={admin["total"]} user={user["total"]}',
        ))

        # ── T2: user no suppressed_by ──
        bad_suppressed = [it for it in user['items'] if it.get('suppressed_by') is not None]
        results.append(assert_(
            len(bad_suppressed) == 0,
            'T2 user no suppressed_by',
            f'leak={len(bad_suppressed)} of {len(user["items"])}',
        ))

        # ── T3: user no affects_health=False ──
        bad_affect = [it for it in user['items'] if it.get('affects_health') is False]
        results.append(assert_(
            len(bad_affect) == 0,
            'T3 user no affects_health=False',
            f'leak={len(bad_affect)}',
        ))

        # ── T4: alarm_stats both modes return same shape ──
        stats_user = alarm_facade.alarm_stats(pid, view_mode='user')
        stats_admin = alarm_facade.alarm_stats(pid, view_mode='admin')
        expected_keys = {'triggered', 'acknowledged', 'processing', 'resolved',
                         'closed', 'ignored', 'pending', 'handled', 'last_24h',
                         'devices', 'trend_24h', 'trend_7d'}
        shape_ok = (set(stats_user.keys()) >= expected_keys
                    and set(stats_admin.keys()) >= expected_keys)
        results.append(assert_(
            shape_ok,
            'T4 alarm_stats shape complete',
            f'keys={sorted(stats_user.keys())}',
        ))

        # ── T5: alarm_stats user pending <= admin pending (admin sees more) ──
        results.append(assert_(
            stats_admin['pending'] >= stats_user['pending'],
            'T5 admin pending >= user pending',
            f"admin={stats_admin['pending']} user={stats_user['pending']}",
        ))

        # ── T6: top_alarm_devices hours param works ──
        top_24h = alarm_facade.top_alarm_devices(pid, view_mode='user', hours=24, limit=5)
        top_168h = alarm_facade.top_alarm_devices(pid, view_mode='user', hours=168, limit=5)
        results.append(assert_(
            isinstance(top_24h, list) and isinstance(top_168h, list),
            'T6 top_alarm_devices returns list',
            f'24h={len(top_24h)} 168h={len(top_168h)}',
        ))

        # ── T7: device_alarm_summary admin includes is_in_dict field ──
        did = find_test_device_id(pid)
        if did is None:
            results.append(assert_(False, 'T7 no device with alarms for summary test'))
        else:
            sum_admin = alarm_facade.device_alarm_summary(did, view_mode='admin')
            has_is_in_dict = all('is_in_dict' in c for c in sum_admin.get('codes', []))
            results.append(assert_(
                has_is_in_dict,
                'T7 device_alarm_summary admin has is_in_dict field',
                f'codes={len(sum_admin.get("codes", []))}',
            ))

            # ── T8: device_alarm_summary admin sees >= codes than user ──
            sum_user = alarm_facade.device_alarm_summary(did, view_mode='user')
            admin_codes = len(sum_admin.get('codes', []))
            user_codes = len(sum_user.get('codes', []))
            results.append(assert_(
                admin_codes >= user_codes,
                'T8 admin codes >= user codes',
                f'admin={admin_codes} user={user_codes}',
            ))

        # ── T9: device_facade.list_devices admin >= user ──
        dev_admin = device_facade.list_devices(pid, view_mode='admin')
        dev_user = device_facade.list_devices(pid, view_mode='user')
        results.append(assert_(
            len(dev_admin) >= len(dev_user),
            'T9 device_facade admin devices >= user',
            f'admin={len(dev_admin)} user={len(dev_user)}',
        ))

        # ── T10: device_facade.device_stats KPI shape ──
        stats_user = device_facade.device_stats(pid, view_mode='user')
        expected_keys = {'total', 'online', 'offline', 'fault', 'online_rate', 'yesterday_online_rate'}
        results.append(assert_(
            set(stats_user.keys()) >= expected_keys,
            'T10 device_stats KPI shape complete',
            f'total={stats_user["total"]} online={stats_user["online"]} rate={stats_user["online_rate"]}',
        ))

        # ── T11: device_facade.device_detail by id ──
        if dev_admin:
            sample_did = dev_admin[0]['id']
            detail = device_facade.device_detail(sample_did, view_mode='admin')
            results.append(assert_(
                detail is not None and detail.get('id') == sample_did,
                'T11 device_detail returns valid dict',
                f'sample_id={sample_did}',
            ))
        else:
            results.append(assert_(False, 'T11 no device for detail test'))

        passed = sum(results)
        total = len(results)
        print(f'\n=== {passed}/{total} PASS ===')
        return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
