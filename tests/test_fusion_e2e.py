"""Spec C 端到端: 合成真值 → pipeline.process → device_position_current. 含对抗用例.

诚实标注: 证明内部一致性 (流水线正确组合), 非现实精度. n/Q/R 现实调参待现场实采.
"""
import math
import pytest
from datetime import datetime, timezone, timedelta
from app.extensions import db as _db
from app.models import Project, Device
from app.models.position import DevicePositionCurrent


def _rssi(a, n, d):
    return round(a - 10 * n * math.log10(max(d, 0.1)))


@pytest.fixture()
def e2e_world(app):
    with app.app_context():
        proj = Project(name='__e2e_tri__', code='__e2e_tri__'); _db.session.add(proj); _db.session.flush()
        terminal = Device(name='__e2e_term__', device_type='对讲机', status='online',
                          project_id=proj.id, sn='__E2E_TRI_SN__',
                          positioning_capability='multi_beacon_rssi')
        bs = [Device(name=f'__e2e_b{i}__', device_type='信标', project_id=proj.id,
                     major=210, minor=i, indoor_pos_x=x, indoor_pos_y=y,
                     floor_id=24, area_id=10, tx_power=-59)
              for i, (x, y) in enumerate([(0, 0), (10, 0), (10, 10), (0, 10)], start=1)]
        _db.session.add(terminal); _db.session.add_all(bs); _db.session.commit()
        data = {'project_id': proj.id, 'terminal_id': terminal.id,
                'beacon_ids': [b.id for b in bs], 'bxy': [(0, 0, 1), (10, 0, 2), (10, 10, 3), (0, 10, 4)]}
        yield data
        DevicePositionCurrent.query.filter_by(device_id=terminal.id).delete()
        Device.query.filter(Device.id.in_([terminal.id] + data['beacon_ids'])).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def _obs(term_id, bxy, tx, ty, n=2.5, ts=None, noise_fn=None):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    beacons = []
    for (bx, by, minor) in bxy:
        d = math.hypot(bx - tx, by - ty)
        r = _rssi(-59, n, d)
        if noise_fn:
            r = noise_fn(minor, r)
        beacons.append(BeaconObservation(major=210, minor=minor, rssi=r))
    return PositionObservation(device_id=term_id, device_code='__E2E_TRI_SN__',
                               ts=ts or datetime.now(timezone.utc), beacons=beacons)


def test_e2e_accuracy_within_tolerance(app, e2e_world):
    from app.positioning import pipeline
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']; bxy = e2e_world['bxy']
    get_filter_store().drop(tid)
    with app.app_context():
        errs = []
        for k, (tx, ty) in enumerate([(3, 4), (5, 5), (7, 2), (2, 8)]):
            ts = datetime.now(timezone.utc) + timedelta(seconds=k)
            pipeline.process(_obs(tid, bxy, tx, ty, ts=ts))
            cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
            assert cur is not None and cur.mode == 'indoor' and cur.floor_id == 24
            errs.append(math.hypot(cur.indoor_x - tx, cur.indoor_y - ty))
        assert sum(errs) / len(errs) < 2.5, f'mean err {sum(errs)/len(errs):.2f}m'


def test_e2e_outlier_rejected(app, e2e_world):
    """注入一个离群信标 RSSI, 经几帧后 Hampel 剔除, 结果不被严重带偏."""
    from app.positioning import pipeline
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']; bxy = e2e_world['bxy']
    get_filter_store().drop(tid)
    with app.app_context():
        for k in range(5):
            ts = datetime.now(timezone.utc) + timedelta(seconds=k)
            pipeline.process(_obs(tid, bxy, 5, 5, ts=ts))
        ts = datetime.now(timezone.utc) + timedelta(seconds=6)
        pipeline.process(_obs(tid, bxy, 5, 5, ts=ts, noise_fn=lambda m, r: 0 if m == 1 else r))
        cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
        assert math.hypot(cur.indoor_x - 5, cur.indoor_y - 5) < 3.0


def test_e2e_collinear_falls_back(app, e2e_world):
    """所有信标坐标共线 → WLS None → 路由落 nearest_beacon (仍出 indoor, 信标级)."""
    from app.positioning import pipeline
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']
    get_filter_store().drop(tid)
    with app.app_context():
        for bid in e2e_world['beacon_ids']:
            Device.query.get(bid).indoor_pos_y = 0.0
        _db.session.commit()
        obs = PositionObservation(device_id=tid, device_code='__E2E_TRI_SN__', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=210, minor=i, rssi=-60 - i) for i in (1, 2, 3, 4)])
        pipeline.process(obs)
        cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
        assert cur is not None and cur.mode == 'indoor'
