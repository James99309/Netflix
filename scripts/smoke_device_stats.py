"""设备中心 stats API smoke 验证.

验证点:
- GET /api/devices/stats?project_id=&system_id= 返回 {total, online, offline, fault, online_rate, yesterday_online_rate}
- GET /api/devices/online-trend?project_id=&hours=24&bucket=1h 返回 24 点数组
- GET /api/devices/by-type-stats?project_id= 返回 [{product_type, count}]
- GET /api/devices/by-system-stats?project_id= 返回 [{system_id, system_name, total, online, offline, fault, online_rate}]
- 各接口尊重 system_id 过滤（不传=项目总，传=单系统）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Use a dedicated smoke PG database to avoid SQLite incompatibilities
os.environ['DATABASE_URL'] = 'postgresql://netflex:netflex_dev_pw@db:5432/netflex_smoke'
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

import app as app_pkg
app_pkg._auto_migrate = lambda: None  # type: ignore

from app import create_app, db
from app.models.user import User
from app.models.device import Device
from app.models.org import Project, System
from flask_jwt_extended import create_access_token
from sqlalchemy import text, inspect


def _reset_db(application):
    """Drop and recreate all tables, bypassing circular FK dependency via raw SQL."""
    with application.app_context():
        insp = inspect(db.engine)
        existing = insp.get_table_names()
        if existing:
            # Drop all tables using CASCADE to handle circular FKs
            with db.engine.connect() as conn:
                conn.execute(text('SET session_replication_role = replica'))
                for tbl in existing:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{tbl}" CASCADE'))
                conn.execute(text('SET session_replication_role = DEFAULT'))
                conn.commit()
        db.create_all()


def setup():
    application = create_app()
    _reset_db(application)
    with application.app_context():
        u = User(account='admin', role='admin')
        u.set_password('x' * 8)
        db.session.add(u)
        p = Project(name='P1')
        db.session.add(p)
        db.session.flush()
        s1 = System(name='S1', project_id=p.id)
        s2 = System(name='S2', project_id=p.id)
        db.session.add_all([s1, s2])
        db.session.flush()
        # 5 在线 S1, 2 离线 S1, 1 故障 S2, 3 在线 S2
        for i in range(5):
            db.session.add(Device(name=f's1-on-{i}', device_type='radio', status='online',
                                  is_online=True, project_id=p.id, system_id=s1.id))
        for i in range(2):
            db.session.add(Device(name=f's1-off-{i}', device_type='radio', status='offline',
                                  is_online=False, project_id=p.id, system_id=s1.id))
        db.session.add(Device(name='s2-fault', device_type='radio', status='fault',
                              is_online=False, project_id=p.id, system_id=s2.id))
        for i in range(3):
            db.session.add(Device(name=f's2-on-{i}', device_type='radio', status='online',
                                  is_online=True, project_id=p.id, system_id=s2.id))
        db.session.commit()
        return application, p.id, s1.id, s2.id


def admin_jwt(application):
    with application.app_context():
        u = User.query.filter_by(account='admin').first()
        return create_access_token(identity=str(u.id),
                                   additional_claims={'type': 'admin', 'role': 'admin', 'account': 'admin'})


def main():
    app, pid, s1_id, s2_id = setup()
    client = app.test_client()
    h = {'Authorization': f'Bearer {admin_jwt(app)}'}

    print('=== 1. /api/devices/stats project total ===')
    resp = client.get(f'/api/devices/stats?project_id={pid}', headers=h)
    assert resp.status_code == 200, f'status={resp.status_code} body={resp.data}'
    body = resp.get_json()
    assert body['total'] == 11, f'total expected 11, got {body}'
    assert body['online'] == 8, f'online expected 8, got {body}'
    assert body['offline'] == 2, f'offline expected 2, got {body}'
    assert body['fault'] == 1, f'fault expected 1, got {body}'
    assert 0 < body['online_rate'] <= 1, f'online_rate out of range: {body}'
    print(f'  OK project total: {body}')

    print('=== 2. /api/devices/stats system S1 ===')
    resp = client.get(f'/api/devices/stats?project_id={pid}&system_id={s1_id}', headers=h)
    assert resp.status_code == 200, f'status={resp.status_code} body={resp.data}'
    body = resp.get_json()
    assert body['total'] == 7, f'total expected 7, got {body}'
    assert body['online'] == 5, f'online expected 5, got {body}'
    print(f'  OK system S1: {body}')

    print('=== 3. /api/devices/online-trend ===')
    resp = client.get(f'/api/devices/online-trend?project_id={pid}&hours=24&bucket=1h', headers=h)
    assert resp.status_code == 200, f'status={resp.status_code} body={resp.data}'
    pts = resp.get_json()['points']
    assert len(pts) == 24, f'expected 24 points, got {len(pts)}'
    assert all('ts' in p and 'online_rate' in p for p in pts), f'missing keys in points: {pts[0]}'
    print(f'  OK trend points: {len(pts)}')

    print('=== 3b. /api/devices/online-trend hours clamp ===')
    resp = client.get(f'/api/devices/online-trend?project_id={pid}&hours=99999&bucket=1h', headers=h)
    assert resp.status_code == 200
    pts = resp.get_json()['points']
    assert len(pts) == 168, f'expected 168 (clamped), got {len(pts)}'
    print(f'  ✓ hours clamped to 168')

    print('=== 4. /api/devices/by-type-stats ===')
    resp = client.get(f'/api/devices/by-type-stats?project_id={pid}', headers=h)
    assert resp.status_code == 200, f'status={resp.status_code} body={resp.data}'
    body = resp.get_json()['items']
    assert any(item['product_type'] == 'radio' and item['count'] == 11 for item in body), \
        f'expected radio=11 in {body}'
    print(f'  OK by-type: {body}')

    print('=== 5. /api/devices/by-system-stats ===')
    resp = client.get(f'/api/devices/by-system-stats?project_id={pid}', headers=h)
    assert resp.status_code == 200, f'status={resp.status_code} body={resp.data}'
    items = resp.get_json()['items']
    by_id = {x['system_id']: x for x in items}
    assert by_id[s1_id]['total'] == 7 and by_id[s1_id]['online'] == 5, \
        f'S1 expected total=7 online=5, got {by_id.get(s1_id)}'
    assert by_id[s2_id]['total'] == 4 and by_id[s2_id]['fault'] == 1, \
        f'S2 expected total=4 fault=1, got {by_id.get(s2_id)}'
    print(f'  OK by-system: {items}')

    print('\n[ALL PASS] smoke_device_stats')


if __name__ == '__main__':
    main()
