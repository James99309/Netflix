"""BR-02 / BR-03 冒烟验证 - edge_gateway JWT 对受限端点的访问

用法:
    venv/bin/python scripts/smoke_edge_gateway_api.py

验证点:
- service-token 签发后,可用于 POST /api/alarms/batch
- PATCH /api/devices/by-code/{code} (is_online / status / active_time 字段可写)
- PATCH by-code 对未白名单字段(如 name)不生效
- applet / 无 token 被拒
- service-account 被禁用后立刻失效(短路撤销)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DATABASE_URL', 'sqlite:///:memory:')
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

from app import create_app, db
from app.models.user import User
from app.models.device import Device
from app.models.alarm import AlarmCode
from flask_jwt_extended import create_access_token


def setup():
    import app as app_pkg
    app_pkg._auto_migrate = lambda: None  # type: ignore
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        admin = User(account='admin', role='admin')
        admin.set_password('x' * 8)
        db.session.add(admin)
        db.session.add(Device(name='测试设备', device_type='radio', device_code='DEV-001', status='offline'))
        db.session.add(AlarmCode(code='21', name='低电量'))
        db.session.commit()
    return app


def admin_jwt(app):
    with app.app_context():
        u = User.query.filter_by(account='admin').first()
        return create_access_token(
            identity=str(u.id),
            additional_claims={'type': 'admin', 'role': 'admin', 'account': 'admin'},
        )


def main():
    app = setup()
    client = app.test_client()
    admin_h = {'Authorization': f'Bearer {admin_jwt(app)}'}

    print('=== prep: create service_account + obtain edge token ===')
    resp = client.post(
        '/api/admin/service-accounts',
        headers=admin_h,
        json={'name': 'edge-smoke', 'role': 'edge_gateway'},
    )
    assert resp.status_code == 201, resp.data
    api_key = resp.get_json()['api_key']
    sa_id = resp.get_json()['id']
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': 'f' * 64},
    )
    assert resp.status_code == 200, resp.data
    edge_token = resp.get_json()['token']
    edge_h = {'Authorization': f'Bearer {edge_token}'}
    print(f'  ✓ got edge_gateway JWT (sa_id={sa_id})')

    print('=== 1. BR-02: PATCH /api/devices/by-code/DEV-001 updates whitelisted fields ===')
    resp = client.patch(
        '/api/devices/by-code/DEV-001',
        headers=edge_h,
        json={'is_online': True, 'status': 'online', 'active_time': 1700000000},
    )
    assert resp.status_code == 200, resp.data
    body = resp.get_json()
    assert body['is_online'] is True
    assert body['status'] == 'online'
    assert body['active_time'] == 1700000000
    print('  ✓ whitelisted fields updated')

    print('=== 2. BR-02: non-whitelisted field (name) silently ignored → 400 if only non-allowed ===')
    resp = client.patch(
        '/api/devices/by-code/DEV-001',
        headers=edge_h,
        json={'name': 'HACKED'},
    )
    assert resp.status_code == 400, resp.data
    with app.app_context():
        assert Device.query.filter_by(device_code='DEV-001').first().name == '测试设备'
    print('  ✓ name mutation blocked')

    print('=== 3. BR-02: unknown code → 404 ===')
    resp = client.patch(
        '/api/devices/by-code/DOES-NOT-EXIST',
        headers=edge_h,
        json={'is_online': True},
    )
    assert resp.status_code == 404
    print('  ✓ unknown code rejected')

    print('=== 4. BR-03: POST /api/alarms/batch with edge_gateway token ===')
    resp = client.post(
        '/api/alarms/batch',
        headers=edge_h,
        json={'events': [{'device_id': 1, 'alarm_type': '21', 'alarm_value': 1}]},
    )
    assert resp.status_code == 200, resp.data
    assert resp.get_json()['inserted'] == 1
    print('  ✓ batch alarms accepted')

    print('=== 5. BR-03: GET /api/alarm-codes with edge_gateway token ===')
    resp = client.get('/api/alarm-codes', headers=edge_h)
    assert resp.status_code == 200, resp.data
    assert any(c['code'] == '21' for c in resp.get_json())
    print('  ✓ alarm-codes readable')

    print('=== 6. Negative: no token → 401 ===')
    resp = client.patch('/api/devices/by-code/DEV-001', json={'is_online': False})
    assert resp.status_code == 401, resp.data
    print('  ✓ anonymous blocked')

    print('=== 7. Negative: applet token → 403 ===')
    with app.app_context():
        applet_tok = create_access_token(
            identity='1',
            additional_claims={'type': 'applet', 'role': 'operator'},
        )
    resp = client.patch(
        '/api/devices/by-code/DEV-001',
        headers={'Authorization': f'Bearer {applet_tok}'},
        json={'is_online': False},
    )
    assert resp.status_code == 403, resp.data
    print('  ✓ applet token blocked')

    print('=== 8. Revocation: disable SA → edge token immediately 403 on role_required endpoints ===')
    resp = client.delete(f'/api/admin/service-accounts/{sa_id}', headers=admin_h)
    assert resp.status_code == 200
    resp = client.patch(
        '/api/devices/by-code/DEV-001',
        headers=edge_h,
        json={'is_online': False},
    )
    assert resp.status_code == 403, f'expected 403 got {resp.status_code}: {resp.data}'
    print('  ✓ disabled SA short-circuit works')

    print('\nAll 8 BR-02/BR-03 smoke checks passed ✅')


if __name__ == '__main__':
    main()
