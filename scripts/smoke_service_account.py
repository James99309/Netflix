"""BR-01 冒烟验证脚本 - 不依赖 pytest

用法:
    venv/bin/python scripts/smoke_service_account.py

验证点:
- service_accounts 表能创建
- POST /api/admin/service-accounts 能创建账号并返回 api_key (只一次)
- POST /api/auth/service-token 学习模式 → 成功 + 写入指纹
- POST /api/auth/service-token 相同指纹 → 成功
- POST /api/auth/service-token 不同指纹 → 403
- POST /api/auth/service-token 错 api_key → 401
- DELETE service-account 后 → 401
"""
import os
import sys
import json
import secrets

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DATABASE_URL', 'sqlite:///:memory:')
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

from app import create_app, db
from app.models.service_account import ServiceAccount
from app.models.user import User
from flask_jwt_extended import create_access_token


def setup():
    # 不跑完整 auto-migrate(依赖很多表);直接 db.create_all()
    # 要求:JWT_SECRET_KEY / SQLALCHEMY_DATABASE_URI 已设置
    import app as app_pkg
    # monkey-patch auto_migrate 避免触发全量表迁移
    app_pkg._auto_migrate = lambda: None  # type: ignore
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        # 造一个 admin 用户用于调管理端点
        admin = User(account='admin', role='admin')
        admin.set_password('x' * 8)
        db.session.add(admin)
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
    jwt = admin_jwt(app)
    AUTH = {'Authorization': f'Bearer {jwt}'}

    print('=== 1. Create service account ===')
    resp = client.post(
        '/api/admin/service-accounts',
        headers=AUTH,
        json={'name': 'edge-site-001', 'role': 'edge_gateway', 'project_id': None},
    )
    assert resp.status_code == 201, f'expected 201, got {resp.status_code}: {resp.data}'
    created = resp.get_json()
    api_key = created['api_key']
    sa_id = created['id']
    assert api_key.startswith('sk_live_'), api_key
    print(f'  ✓ created sa_id={sa_id} api_key={api_key[:12]}...')

    print('=== 2. Duplicate name -> 409 ===')
    resp = client.post(
        '/api/admin/service-accounts',
        headers=AUTH,
        json={'name': 'edge-site-001', 'role': 'edge_gateway'},
    )
    assert resp.status_code == 409, resp.data
    print('  ✓ duplicate name rejected')

    print('=== 3. service-token: learn mode (first fp) ===')
    fp1 = 'a' * 64
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': fp1},
    )
    assert resp.status_code == 200, f'{resp.status_code}: {resp.data}'
    jwt_body = resp.get_json()
    assert 'token' in jwt_body
    print(f'  ✓ learn-mode success; fp locked')

    print('=== 4. service-token: same fp -> success ===')
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': fp1},
    )
    assert resp.status_code == 200
    print('  ✓ matching fingerprint accepted')

    print('=== 5. service-token: different fp -> 403 ===')
    fp2 = 'b' * 64
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': fp2},
    )
    assert resp.status_code == 403, f'expected 403 got {resp.status_code}: {resp.data}'
    assert 'fingerprint' in resp.get_json()['error']
    print('  ✓ fingerprint mismatch rejected')

    print('=== 6. service-token: bad api_key -> 401 ===')
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': 'sk_live_bogus', 'X-HW-Fingerprint': fp1},
    )
    assert resp.status_code == 401, resp.data
    print('  ✓ bad api_key rejected')

    print('=== 7. service-token: missing fp header -> 400 ===')
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key},
    )
    assert resp.status_code == 400
    print('  ✓ missing fp header rejected')

    print('=== 8. reset-fingerprint then re-learn ===')
    resp = client.post(
        f'/api/admin/service-accounts/{sa_id}/reset-fingerprint',
        headers=AUTH,
        json={'reason': 'motherboard swap test'},
    )
    assert resp.status_code == 200, resp.data
    fp3 = 'c' * 64
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': fp3},
    )
    assert resp.status_code == 200
    print('  ✓ reset + relearn works')

    print('=== 9. disable -> 403 ===')
    resp = client.delete(
        f'/api/admin/service-accounts/{sa_id}',
        headers=AUTH,
    )
    assert resp.status_code == 200
    resp = client.post(
        '/api/auth/service-token',
        headers={'X-API-Key': api_key, 'X-HW-Fingerprint': fp3},
    )
    # deleted_at set -> 按 prefix 已查不到 -> 401
    assert resp.status_code == 401, f'{resp.status_code}: {resp.data}'
    print('  ✓ disabled account rejected')

    print('\nAll 9 smoke checks passed ✅')


if __name__ == '__main__':
    main()
