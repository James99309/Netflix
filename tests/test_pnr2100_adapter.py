"""PNR2100 P2 adapter — Spec B S6.3."""
import pytest
from app.extensions import db as _db
from app.models import Project, Device


@pytest.fixture()
def dev_world(app):
    with app.app_context():
        proj = Project(name='__ad_proj__', code='__ad_proj__'); _db.session.add(proj); _db.session.flush()
        d1 = Device(name='__ad_d1__', device_type='对讲机', project_id=proj.id, sn='SNAD')
        d2 = Device(name='__ad_d2__', device_type='对讲机', project_id=proj.id, sn='SNGP')
        _db.session.add_all([d1, d2]); _db.session.commit()
        ids = {'d1': d1.id, 'd2': d2.id}
        yield ids
        Device.query.filter(Device.id.in_([ids['d1'], ids['d2']])).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_adapter_bluetooth(app, dev_world):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    with app.app_context():
        obs = PNR2100Adapter().to_observation({
            "sn": "SNAD", "kind": "bluetooth",
            "beacons": [{"major": 10801, "minor": 631, "rssi": -60},
                        {"major": 10801, "minor": 632, "rssi": -75}]})
        assert obs is not None
        assert obs.device_id == dev_world['d1']
        assert len(obs.beacons) == 2 and obs.beacons[0].major == 10801 and obs.beacons[0].rssi == -60


def test_adapter_gps(app, dev_world):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    with app.app_context():
        obs = PNR2100Adapter().to_observation({
            "sn": "SNGP", "kind": "gps",
            "points": [{"lng": 114.49, "lat": 38.04, "valid": True, "captured_at": 1768462295019}]})
        assert obs.gps is not None and abs(obs.gps.lng - 114.49) < 1e-6


def test_adapter_unknown_sn(app, dev_world):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    with app.app_context():
        assert PNR2100Adapter().to_observation({"sn": "NOPE", "kind": "gps", "points": []}) is None
