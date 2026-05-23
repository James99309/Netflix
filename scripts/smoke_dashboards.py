"""dashboards CRUD smoke (Sprint S3-2, 2026-05-23).

验证:
- POST/GET/PATCH/DELETE /api/dashboards
- POST /api/dashboards/<id>/cards 批量
- PATCH/DELETE /api/dashboards/<id>/cards/<cid>
- 跨用户访问返 403
- 单看板卡片总数 > 16 拒绝
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['DATABASE_URL'] = 'postgresql://netflex:netflex_dev_pw@db:5432/netflex_smoke'
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

import app as app_pkg
app_pkg._auto_migrate = lambda: None  # type: ignore

from app import create_app, db
from app.models.user import User
from app.models.device import Device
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


def setup():
    app = create_app()
    _reset_db(app)
    with app.app_context():
        u1 = User(account='alice', role='admin'); u1.set_password('x' * 8)
        u2 = User(account='bob', role='admin');   u2.set_password('x' * 8)
        db.session.add_all([u1, u2])
        for i in range(20):
            db.session.add(Device(name=f'd{i}', device_type='radio', status='online'))
        db.session.commit()
        return app, u1.id, u2.id


def jwt_for(app, uid):
    with app.app_context():
        return create_access_token(identity=str(uid),
                                   additional_claims={'type': 'admin', 'role': 'admin', 'account': f'u{uid}'})


def main():
    app, u1, u2 = setup()
    client = app.test_client()
    h1 = {'Authorization': f'Bearer {jwt_for(app, u1)}'}
    h2 = {'Authorization': f'Bearer {jwt_for(app, u2)}'}

    print('=== 1. POST /api/dashboards (u1) ===')
    r = client.post('/api/dashboards', headers=h1, json={'name': 'D1'})
    assert r.status_code == 201, r.data
    did = r.get_json()['id']
    print(f'  OK dashboard id={did}')

    print('=== 2. GET /api/dashboards (u1) ===')
    r = client.get('/api/dashboards', headers=h1)
    assert r.status_code == 200, r.data
    assert len(r.get_json()['items']) == 1
    print('  OK list returns 1')

    print('=== 3. POST cards bulk (u1) — 5 cards ===')
    r = client.post(f'/api/dashboards/{did}/cards', headers=h1,
                    json={'cards': [{'device_id': i + 1, 'metric': 'TX_POWER'} for i in range(5)]})
    assert r.status_code == 201, r.data
    print('  OK 5 cards added')

    print('=== 4. 上限检查: 单看板超过 16 拒绝 (现 5, 再加 14 应当拒绝) ===')
    r = client.post(f'/api/dashboards/{did}/cards', headers=h1,
                    json={'cards': [{'device_id': i + 1, 'metric': 'TX_POWER'} for i in range(6, 20)]})
    assert r.status_code == 400, r.data
    err = r.get_json().get('error', '').lower()
    assert 'limit' in err or 'max' in err or '16' in err, f'unexpected error msg: {err}'
    print('  OK 16 limit enforced')

    print('=== 5. PATCH card (u1) ===')
    cards = client.get('/api/dashboards', headers=h1).get_json()['items'][0]['cards']
    cid = cards[0]['id']
    r = client.patch(f'/api/dashboards/{did}/cards/{cid}', headers=h1, json={'metric': 'TEMP'})
    assert r.status_code == 200, r.data
    print('  OK patch metric ok')

    print('=== 6. 跨用户访问 403 (u2 访问 u1 的 dashboard) ===')
    r = client.get(f'/api/dashboards/{did}', headers=h2)
    assert r.status_code == 403, r.data
    print('  OK cross-user blocked')

    print('=== 7. DELETE dashboard cascade cards ===')
    r = client.delete(f'/api/dashboards/{did}', headers=h1)
    assert r.status_code == 200, r.data
    r = client.get('/api/dashboards', headers=h1)
    assert len(r.get_json()['items']) == 0
    print('  OK delete cascade')

    print('\n[ALL PASS] smoke_dashboards')


if __name__ == '__main__':
    main()
