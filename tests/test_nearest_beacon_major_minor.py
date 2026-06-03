"""NearestBeaconV1 多信标取最强RSSI + (major,minor)解析 — Spec B S6.3."""
import pytest
from datetime import datetime, timezone
from app.extensions import db as _db
from app.models import Project, Device


@pytest.fixture()
def beacons_world(app):
    with app.app_context():
        proj = Project(name='__nb_proj__', code='__nb_proj__'); _db.session.add(proj); _db.session.flush()
        strong = Device(name='__bcn_s__', device_type='信标', project_id=proj.id,
                        major=0x2A31, minor=0x028D, position_lng=114.1, position_lat=38.1)
        weak = Device(name='__bcn_w__', device_type='信标', project_id=proj.id,
                      major=0x2A31, minor=0x028E, position_lng=114.9, position_lat=38.9)
        _db.session.add_all([strong, weak]); _db.session.commit()
        ids = {'strong_id': strong.id, 'weak_id': weak.id}
        yield ids
        Device.query.filter(Device.id.in_([ids['strong_id'], ids['weak_id']])).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_strongest_rssi_by_major_minor(app, beacons_world):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
    with app.app_context():
        obs = PositionObservation(
            device_id=999, device_code='T', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=0x2A31, minor=0x028E, rssi=-85),
                     BeaconObservation(major=0x2A31, minor=0x028D, rssi=-60)])
        pos = NearestBeaconV1().locate(obs)
        assert pos.mode == 'outdoor'
        assert abs(pos.outdoor.lng - 114.1) < 1e-6      # 取了 -60 的强信标
        assert abs(pos.outdoor.lat - 38.1) < 1e-6


def test_beacon_code_path_still_works(app, beacons_world):
    """P1 回归: 传 beacon_code 仍按 device_code 解析."""
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
    from app.models import Device
    with app.app_context():
        # 给 strong 设个 device_code, 用 beacon_code 路径解析
        d = Device.query.get(beacons_world['strong_id']); d.device_code = '__BC_STRONG__'; _db.session.commit()
        obs = PositionObservation(device_id=999, device_code='T', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(beacon_code='__BC_STRONG__', rssi=None)])
        pos = NearestBeaconV1().locate(obs)
        assert pos.mode == 'outdoor' and abs(pos.outdoor.lng - 114.1) < 1e-6


def test_beacon_not_found_unknown(app):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
    with app.app_context():
        obs = PositionObservation(device_id=999, device_code='T', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=999, minor=999, rssi=-50)])
        pos = NearestBeaconV1().locate(obs)
        assert pos.mode == 'unknown'
