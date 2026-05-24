"""alarm-summary v3 smoke (2026-05-24 v2 redesign).

验证:
- codes 范围严格锚到驱动字典 (野告警 stray 实例不出现)
- instances[] 含 8 新字段 (handled_by_name/recovered_at/...)
- handled_by_name / closed_by_name 正确 join users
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
        admin = User(account='admin', role='admin'); admin.set_password('x' * 8)
        operator = User(account='op1', realname='李运维', role='admin'); operator.set_password('x' * 8)
        db.session.add_all([admin, operator]); db.session.flush()

        dt = DriverType(slug='near_end', name='近端机驱动')
        db.session.add(dt); db.session.flush()
        drv = Driver(type_id=dt.id, name='近端机驱动')
        db.session.add(drv); db.session.flush()
        dv = DriverVersion(driver_id=drv.id, version='1.0.0',
                           file_path='/tmp/x.zip', device_models=['NEAR-001'])
        db.session.add(dv); db.session.flush()
        db.session.add(DriverAlarmCode(driver_version_id=dv.id, code='A', name='发无光', level='critical'))
        db.session.add(DriverAlarmCode(driver_version_id=dv.id, code='B', name='收无光', level='warning'))
        pt = ProductType(product_type='近端机', name='测试型号', driver_version_id=dv.id)
        db.session.add(pt); db.session.flush()
        d = Device(name='测试近端机', device_type='近端机', status='online',
                   device_code='TEST-N1', device_type_id=pt.id)
        db.session.add(d); db.session.flush()

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        # 字典内 instance: A triggered (active)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='A', status='triggered',
            alarm_times=2, created_at=now - timedelta(hours=2),
        ))
        # 字典内 instance: B closed (含 v0.6 全字段)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='B', status='closed',
            alarm_times=1, created_at=now - timedelta(hours=12),
            handled_at=now - timedelta(hours=11), handled_by=operator.id,
            recovered_at=now - timedelta(hours=10), recovery_source='auto',
            closed_at=now - timedelta(hours=9), closed_by=operator.id,
            handle_note='已现场处理',
        ))
        # 字典外 stray: X triggered (应被过滤)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='X', status='triggered',
            alarm_times=1, created_at=now - timedelta(hours=1),
        ))
        # 字典外 stray: Y resolved (应被过滤)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='Y', status='resolved',
            alarm_times=1, created_at=now - timedelta(days=2),
            handled_at=now - timedelta(days=1, hours=23),
        ))
        db.session.commit()
        return app, admin.id, d.id


def jwt_for(app, uid):
    with app.app_context():
        return create_access_token(
            identity=str(uid),
            additional_claims={'type': 'admin', 'role': 'admin', 'account': 'admin'},
        )


def main():
    app, uid, did = setup()
    client = app.test_client()
    h = {'Authorization': f'Bearer {jwt_for(app, uid)}'}

    print('=== GET alarm-summary ===')
    r = client.get(f'/api/devices/{did}/alarm-summary', headers=h)
    assert r.status_code == 200, r.data
    body = r.get_json()
    codes = body['codes']

    print('=== 1. codes 严格锚到字典 (野告警过滤) ===')
    code_set = {c['code'] for c in codes}
    assert code_set == {'A', 'B'}, f'expected {{A,B}}, got {code_set}'
    print(f'  OK codes = {sorted(code_set)} (X/Y 已过滤)')

    print('=== 2. instances[] 含 8 新字段 ===')
    by_code = {c['code']: c for c in codes}
    inst_B = by_code['B']['instances'][0]
    required = ['handled_by_name', 'recovered_at', 'recovery_source',
                'closed_at', 'closed_by', 'closed_by_name',
                'handle_note', 'ignore_reason']
    for f in required:
        assert f in inst_B, f'instance missing field {f}'
    print(f'  OK 新字段全 ({len(required)} 个)')

    print('=== 3. handled_by_name / closed_by_name 正确 join ===')
    assert inst_B['handled_by_name'] == '李运维', inst_B.get('handled_by_name')
    assert inst_B['closed_by_name'] == '李运维', inst_B.get('closed_by_name')
    assert inst_B['recovery_source'] == 'auto'
    assert inst_B['handle_note'] == '已现场处理'
    print(f'  OK handled_by_name=李运维, recovery_source=auto')

    print('=== 4. 字典外 instance 不在任何 codes ===')
    for c in codes:
        for inst in c['instances']:
            assert c['code'] in {'A', 'B'}, f'stray code {c["code"]} leaked'
    print(f'  OK 字典外 instance 完全隔离')

    print('\n[ALL PASS] smoke_alarm_summary_v3')


if __name__ == '__main__':
    main()
