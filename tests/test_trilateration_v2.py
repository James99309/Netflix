"""trilateration_v2 组装: 多信标 RSSI → 室内 (x,y) — Spec C 核心."""
import math
from datetime import datetime, timezone
from app.extensions import db as _db
from app.models import Project, Device


def _mk_beacon(proj_id, major, minor, x, y, floor_id, area_id, tx=-59):
    return Device(name=f'__tri_b_{major}_{minor}__', device_type='信标', project_id=proj_id,
                  major=major, minor=minor, indoor_pos_x=x, indoor_pos_y=y,
                  floor_id=floor_id, area_id=area_id, tx_power=tx)


import pytest


@pytest.fixture()
def tri_world(app):
    with app.app_context():
        proj = Project(name='__tri_proj__', code='__tri_proj__'); _db.session.add(proj); _db.session.flush()
        # Use major=9999 to avoid colliding with existing demo beacons (major=200 already in DB)
        bs = [
            _mk_beacon(proj.id, 9999, 1, 0.0, 0.0, 24, 10),
            _mk_beacon(proj.id, 9999, 2, 10.0, 0.0, 24, 10),
            _mk_beacon(proj.id, 9999, 3, 10.0, 10.0, 24, 10),
            _mk_beacon(proj.id, 9999, 4, 0.0, 10.0, 24, 10),
        ]
        _db.session.add_all(bs); _db.session.commit()
        ids = [b.id for b in bs]
        yield {'project_id': proj.id, 'beacon_ids': ids, 'floor_id': 24, 'area_id': 10}
        Device.query.filter(Device.id.in_(ids)).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def _rssi(a, n, d):
    return a - 10 * n * math.log10(max(d, 0.1))


def test_trilateration_recovers_indoor_point(app, tri_world):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.trilateration_v2 import TrilaterationV2
    from app.positioning.engine.state_store import get_filter_store
    get_filter_store().drop(88888)  # clear any leftover Kalman state from prior runs
    bxy = [(0, 0, 9999, 1), (10, 0, 9999, 2), (10, 10, 9999, 3), (0, 10, 9999, 4)]
    true_x, true_y, n = 3.0, 4.0, 2.5
    with app.app_context():
        beacons = [BeaconObservation(major=maj, minor=mino,
                                     rssi=round(_rssi(-59, n, math.hypot(bx - true_x, by - true_y))))
                   for (bx, by, maj, mino) in bxy]
        obs = PositionObservation(device_id=88888, device_code='T', ts=datetime.now(timezone.utc),
                                  beacons=beacons)
        pos = TrilaterationV2().locate(obs)
        assert pos is not None
        assert pos.mode == 'indoor'
        assert pos.indoor.floor_id == 24 and pos.indoor.area_id == 10
        # 含 round 量化误差, 容差放宽
        assert abs(pos.indoor.x - true_x) < 2.0 and abs(pos.indoor.y - true_y) < 2.0
        assert pos.source.startswith('engine_v2')


def test_fewer_than_three_resolved_returns_none(app, tri_world):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.trilateration_v2 import TrilaterationV2
    with app.app_context():
        # 2 个能解析 + 1 个不存在 → 解析成功<3 → None
        obs = PositionObservation(device_id=88888, device_code='T', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=9999, minor=1, rssi=-60),
                     BeaconObservation(major=9999, minor=2, rssi=-65),
                     BeaconObservation(major=9999, minor=999, rssi=-70)])
        assert TrilaterationV2().locate(obs) is None
