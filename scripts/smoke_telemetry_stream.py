"""telemetry_stream SSE route smoke (Sprint S4-2, 2026-05-23).

验证:
- 401: 不带 token
- 401: 错误 token
- 400: 无 subs
- 200 + Content-Type text/event-stream: 正确 token + subs
- 流式 yield: 3s 内收到 hello + 至少 2 个 tick
"""
import os, sys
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
        u = User(account='alice', role='admin'); u.set_password('x' * 8)
        db.session.add(u)
        db.session.add(Device(name='dev1', device_type='radio', status='online'))
        db.session.commit()
        return app, u.id


def main():
    app, uid = setup()
    client = app.test_client()
    with app.app_context():
        token = create_access_token(identity=str(uid),
                                    additional_claims={'type': 'admin', 'role': 'admin', 'account': 'alice'})

    print('=== 1. 401 no token ===')
    r = client.get('/api/telemetry/stream?subs=1:TEMP')
    assert r.status_code == 401, r.data
    print('  OK 401')

    print('=== 2. 401 bad token ===')
    r = client.get('/api/telemetry/stream?subs=1:TEMP&token=bogus')
    assert r.status_code == 401, r.data
    print('  OK 401')

    print('=== 3. 400 no subs ===')
    r = client.get(f'/api/telemetry/stream?token={token}')
    assert r.status_code == 400, r.data
    print('  OK 400')

    print('=== 4. 200 + text/event-stream content-type ===')
    # use buffered=False to keep stream open
    r = client.get(f'/api/telemetry/stream?subs=1:TEMP&token={token}', buffered=False)
    assert r.status_code == 200, r.data
    assert 'text/event-stream' in r.headers.get('Content-Type', ''), r.headers
    # 读 ~3s 累积 chunks
    import time
    start = time.time()
    chunks = []
    for chunk in r.iter_encoded():
        chunks.append(chunk.decode() if isinstance(chunk, bytes) else chunk)
        if time.time() - start > 3.0:
            break
    r.close()
    text_all = ''.join(chunks)
    assert 'event: hello' in text_all, f'no hello: {text_all[:300]}'
    tick_cnt = text_all.count('event: tick')
    assert tick_cnt >= 2, f'expected >=2 ticks in 3s, got {tick_cnt}'
    print(f'  OK content-type + got {tick_cnt} ticks in 3s')

    print('\n[ALL PASS] smoke_telemetry_stream')


if __name__ == '__main__':
    main()
