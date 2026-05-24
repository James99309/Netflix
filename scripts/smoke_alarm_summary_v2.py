"""alarm-summary v2 字段补充 smoke (2026-05-24).

验证:
- stats.last_24h_times 存在且 = 近 24h instances 累计 alarm_times
- codes[].description 透传 DriverAlarmCode.description
- codes[].driver_version_id 透传当前 resolve 的 dv_id
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['DATABASE_URL'] = 'postgresql://netflex:netflex_dev_pw@db:5432/netflex_smoke'
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

import app as app_pkg
app_pkg._auto_migrate = lambda: None  # type: ignore

from datetime import datetime, timedelta, timezone
from app import create_app, db
from app.models.user import User
from app.models.device import Device, ProductType
from app.models.alarm import Alarm
from app.models.driver import Driver, DriverVersion, DriverAlarmCode, DriverType
from flask_jwt_extended import create_access_token
from sqlalchemy import text, inspect


def _reset_db(application):
    with application.app_context():
        insp = inspect(db.engine)
        existing = insp.get_table_names()
        if existing:
            with db.engine.connect() as conn:
                conn.execute(text('SET session_replication_role = replica'))
                for tbl in existing:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{tbl}" CASCADE'))
                conn.execute(text('SET session_replication_role = DEFAULT'))
                conn.commit()
        db.create_all()
        db.session.execute(text(
            "CREATE TABLE IF NOT EXISTS alarm_events ("
            "  id BIGSERIAL, occurred_at TIMESTAMPTZ NOT NULL, "
            "  alarm_id INT NOT NULL, device_id INT NOT NULL, "
            "  alarm_code VARCHAR(20) NOT NULL, event_type VARCHAR(16) NOT NULL, "
            "  PRIMARY KEY (id, occurred_at)"
            ")"
        ))
        db.session.commit()


def setup():
    app = create_app()
    _reset_db(app)
    with app.app_context():
        u = User(account='admin', role='admin'); u.set_password('x' * 8)
        db.session.add(u)
        dt = DriverType(slug='channel_machine', name='信道机驱动')
        db.session.add(dt); db.session.flush()
        drv = Driver(type_id=dt.id, name='信道机驱动')
        db.session.add(drv); db.session.flush()
        dv = DriverVersion(driver_id=drv.id, version='1.0.0',
                           file_path='/tmp/x.zip', device_models=['XDJ-001'])
        db.session.add(dv); db.session.flush()
        db.session.add(DriverAlarmCode(
            driver_version_id=dv.id, code='2', name='温度过高告警',
            description='功放温度超过 60C 时触发', level='critical',
        ))
        db.session.add(DriverAlarmCode(
            driver_version_id=dv.id, code='5', name='驻波比告警',
            level='warning',
        ))
        pt = ProductType(product_type='信道机', name='测试型号',
                         driver_version_id=dv.id)
        db.session.add(pt); db.session.flush()
        d = Device(name='测试信道机', device_type='信道机', status='online',
                   device_code='TEST-001', device_type_id=pt.id)
        db.session.add(d); db.session.flush()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='2', status='triggered',
            alarm_times=2, created_at=now - timedelta(hours=1),
        ))
        db.session.add(Alarm(
            device_id=d.id, alarm_type='5', status='recovered',
            alarm_times=1, created_at=now - timedelta(hours=12),
            handled_at=now - timedelta(hours=10),
        ))
        db.session.add(Alarm(
            device_id=d.id, alarm_type='2', status='recovered',
            alarm_times=4, created_at=now - timedelta(days=5),
            handled_at=now - timedelta(days=4, hours=23),
        ))
        db.session.commit()
        return app, u.id, d.id, dv.id


def jwt_for(app, uid):
    with app.app_context():
        return create_access_token(
            identity=str(uid),
            additional_claims={'type': 'admin', 'role': 'admin', 'account': 'admin'},
        )


def main():
    app, uid, did, dv_id = setup()
    client = app.test_client()
    h = {'Authorization': f'Bearer {jwt_for(app, uid)}'}

    print('=== GET /api/devices/<id>/alarm-summary ===')
    r = client.get(f'/api/devices/{did}/alarm-summary', headers=h)
    assert r.status_code == 200, r.data
    body = r.get_json()

    print('=== 1. stats.last_24h_times 存在 ===')
    assert 'last_24h_times' in body['stats'], body['stats']
    # 近 24h: code=2 当前触发 (2 次) + code=5 近 12h 恢复 handled_at 在 24h 内 (1 次)
    # 注: 5 天前那条 handled_at 在 4d23h 前, 远超 24h, 不计
    assert body['stats']['last_24h_times'] == 3, f'expected 3 got {body["stats"]["last_24h_times"]}'
    print(f'  OK last_24h_times = {body["stats"]["last_24h_times"]}')

    print('=== 2. codes[].description 透传 ===')
    by_code = {c['code']: c for c in body['codes']}
    assert by_code['2']['description'] == '功放温度超过 60C 时触发', \
        f'expected description, got {by_code["2"].get("description")}'
    assert by_code['5']['description'] is None
    print(f'  OK code=2 description="{by_code["2"]["description"]}"')

    print('=== 3. codes[].driver_version_id 透传 ===')
    assert by_code['2']['driver_version_id'] == dv_id
    assert by_code['5']['driver_version_id'] == dv_id
    print(f'  OK driver_version_id = {dv_id}')

    print('\n[ALL PASS] smoke_alarm_summary_v2')


if __name__ == '__main__':
    main()
