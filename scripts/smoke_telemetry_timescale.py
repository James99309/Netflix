"""TimescaleStore smoke (2026-05-23, 真实数据接入).

验证:
1. TimescaleStore.latest 从 device_param_values 读真实当前值 (try float)
2. TimescaleStore.latest_batch 批量读 + stale 判定 (>60s age)
3. TimescaleStore.query 从 device_telemetry_ts hypertable 读时序 (raw + 1m agg)
4. upsert endpoint POST /api/devices/by-code/.../params 同时写两张表
5. factory 默认走 TimescaleStore; TELEMETRY_STORE=mock 时切回 MockTelemetryStore
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['DATABASE_URL'] = 'postgresql://netflex:netflex_dev_pw@db:5432/netflex_smoke'
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

import app as app_pkg
app_pkg._auto_migrate = lambda: None  # type: ignore

from datetime import datetime, timedelta
from app import create_app, db
from app.models.user import User
from app.models.device import Device
from app.models.device_param_value import DeviceParamValue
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
        # 手建 device_telemetry_ts (smoke 不走主 migration, 这里只起最简表, 无 hypertable)
        db.session.execute(text(
            "CREATE TABLE IF NOT EXISTS device_telemetry_ts ("
            "  ts TIMESTAMP NOT NULL, device_id INTEGER NOT NULL, "
            "  metric VARCHAR(64) NOT NULL, value NUMERIC, "
            "  PRIMARY KEY (ts, device_id, metric)"
            ")"
        ))
        db.session.commit()


def setup():
    app = create_app()
    _reset_db(app)
    with app.app_context():
        u = User(account='admin', role='admin'); u.set_password('x' * 8)
        db.session.add(u)
        d1 = Device(name='dev1', device_type='radio', status='online', device_code='D001')
        d2 = Device(name='dev2', device_type='radio', status='online', device_code='D002')
        db.session.add_all([d1, d2])
        db.session.flush()
        # 数值 + 字符串混合, 验证只入数值
        now = datetime.utcnow().replace(microsecond=0)
        old = now - timedelta(seconds=120)  # 过期 stale 测试
        for did, code, val, ts in [
            (d1.id, 'TEMP',   '42.5',   now),
            (d1.id, 'VSWR',   '1.35',   now),
            (d1.id, 'STATUS', 'normal', now),   # 字符串, 跳过时序
            (d2.id, 'TEMP',   '38.0',   old),   # 过期点 → stale
        ]:
            db.session.add(DeviceParamValue(device_id=did, param_code=code, value=val, updated_at=ts))
        # 时序点 (历史 5 个分钟, 给 query 测试)
        for i in range(5):
            db.session.execute(text(
                "INSERT INTO device_telemetry_ts (ts, device_id, metric, value) VALUES (:ts, :d, :m, :v) "
                "ON CONFLICT DO NOTHING"
            ), {'ts': now - timedelta(minutes=4 - i), 'd': d1.id, 'm': 'TEMP', 'v': 40 + i})
        db.session.commit()
        return app, u.id, d1.id, d2.id


def main():
    app, uid, d1, d2 = setup()
    client = app.test_client()
    with app.app_context():
        # 强制重置 store singleton (smoke 进程可能 import 过)
        from app.services.telemetry_store import reset_store_singleton, get_telemetry_store, TimescaleStore, MockTelemetryStore
        reset_store_singleton()
        os.environ.pop('TELEMETRY_STORE', None)

        store = get_telemetry_store()
        assert isinstance(store, TimescaleStore), f'default factory should be TimescaleStore, got {type(store)}'
        print('=== 1. factory default = TimescaleStore ===')
        print('  OK')

        print('=== 2. latest: 数值参数返回 (ts, float) ===')
        result = store.latest(d1, 'TEMP')
        assert result is not None
        ts, v = result
        assert v == 42.5, f'expected 42.5, got {v}'
        print(f'  OK ({ts.isoformat()}, {v})')

        print('=== 3. latest: 字符串参数返回 None (无法 float) ===')
        result = store.latest(d1, 'STATUS')
        assert result is None, f'expected None for string param, got {result}'
        print('  OK')

        print('=== 4. latest: 不存在参数返回 None ===')
        assert store.latest(d1, 'NONEXIST') is None
        print('  OK')

        print('=== 5. latest_batch: stale 判定 (>60s) ===')
        items = store.latest_batch([
            (d1, 'TEMP', None),
            (d2, 'TEMP', None),
            (d1, 'STATUS', None),
            (d1, 'NONEXIST', None),
        ])
        by_key = {(i['d'], i['m']): i for i in items}
        # d1/TEMP: 新鲜
        assert by_key[(d1, 'TEMP')]['v'] == 42.5
        assert by_key[(d1, 'TEMP')]['stale'] is False
        # d2/TEMP: 120s 前 → stale
        assert by_key[(d2, 'TEMP')]['v'] == 38.0
        assert by_key[(d2, 'TEMP')]['stale'] is True
        # d1/STATUS: float 失败 → v=None
        assert by_key[(d1, 'STATUS')]['v'] is None
        # NONEXIST: 表里无 → v=None ts=None
        assert by_key[(d1, 'NONEXIST')]['v'] is None
        assert by_key[(d1, 'NONEXIST')]['ts'] is None
        print(f'  OK (4/4 items handled correctly)')

        print('=== 6. query: raw 取 5 个历史点 ===')
        now = datetime.utcnow()
        pts = store.query(d1, 'TEMP', now - timedelta(minutes=10), now, agg='raw')
        assert len(pts) >= 5, f'expected >=5 points, got {len(pts)}'
        # 值应该是 40,41,42,43,44 (顺序)
        vs = [p[1] for p in pts]
        assert vs[0] == 40 and vs[-1] == 44, f'unexpected values: {vs}'
        print(f'  OK ({len(pts)} points, first={vs[0]}, last={vs[-1]})')

        print('=== 7. query: 1m 聚合 ===')
        pts = store.query(d1, 'TEMP', now - timedelta(minutes=10), now, agg='1m')
        assert len(pts) >= 5
        print(f'  OK ({len(pts)} bucket points)')

        print('=== 8. factory: TELEMETRY_STORE=mock 切回 Mock ===')
        reset_store_singleton()
        os.environ['TELEMETRY_STORE'] = 'mock'
        store2 = get_telemetry_store()
        assert isinstance(store2, MockTelemetryStore), f'expected MockTelemetryStore, got {type(store2)}'
        print('  OK')
        # 恢复环境
        os.environ.pop('TELEMETRY_STORE', None)
        reset_store_singleton()

    # 9. upsert endpoint 同时写两张表
    print('=== 9. upsert endpoint 同时写 device_param_values + device_telemetry_ts ===')
    with app.app_context():
        token = create_access_token(identity=str(uid), additional_claims={
            'type': 'admin', 'role': 'admin', 'account': 'admin'
        })
    h = {'Authorization': f'Bearer {token}'}
    r = client.post('/api/devices/by-code/D001/params', headers=h, json={
        'params': [
            {'paramCode': 'POWER', 'paramName': '功率', 'value': '12.5', 'unit': 'dBm'},
            {'paramCode': 'FLAG',  'paramName': '工作模式', 'value': 'active'},  # 字符串
        ]
    })
    assert r.status_code == 200, r.data
    body = r.get_json()
    assert body['upserted'] == 2
    assert body['ts_rows'] == 1, f'expected 1 numeric ts_row, got {body["ts_rows"]}'
    print(f'  OK upsert response: {body}')
    # 验证 device_telemetry_ts 真的多了一条
    with app.app_context():
        cnt = db.session.execute(text(
            "SELECT COUNT(*) FROM device_telemetry_ts WHERE device_id = :d AND metric = 'POWER'"
        ), {'d': d1}).scalar()
        assert cnt >= 1, f'expected >=1 ts row for POWER, got {cnt}'
    print(f'  OK ts_row inserted ({cnt} POWER row(s) in hypertable)')

    print('\n[ALL PASS] smoke_telemetry_timescale')


if __name__ == '__main__':
    main()
