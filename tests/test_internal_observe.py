"""内部 observe → P2 adapter → pipeline — Spec B S6.3."""
import pytest
from app.extensions import db as _db
from app.models import Project, Device

from app.routes.internal_terminal import _INTERNAL_TOKEN as _IT
INT = {"X-Internal-Token": _IT}


@pytest.fixture()
def observe_world(app):
    with app.app_context():
        proj = Project(name='__ob_proj__', code='__ob_proj__'); _db.session.add(proj); _db.session.flush()
        dev = Device(name='__ob_dev__', device_type='对讲机', project_id=proj.id, sn='SNOB')
        bcn = Device(name='__ob_bcn__', device_type='信标', project_id=proj.id,
                     major=10801, minor=631, position_lng=114.2, position_lat=38.2)  # outdoor 信标 (无 Area/Floor FK)
        _db.session.add_all([dev, bcn]); _db.session.commit()
        ids = {'sn': 'SNOB', 'dev': dev.id, 'bcn': bcn.id, 'proj': proj.id}
        yield ids
        from app.models.position import DevicePositionCurrent
        from sqlalchemy import text
        DevicePositionCurrent.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        _db.session.execute(text("DELETE FROM device_positions_ts WHERE device_id = :d"), {"d": dev.id})
        Device.query.filter(Device.id.in_([dev.id, bcn.id])).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_observe_bluetooth_writes_position(app, observe_world):
    with app.test_client() as c:
        r = c.post('/internal/positioning/observe', headers=INT, json={
            'sn': 'SNOB', 'kind': 'bluetooth',
            'beacons': [{'major': 10801, 'minor': 631, 'rssi': -55}]})
        assert r.status_code == 200
        assert r.get_json()['data']['next_second'] == 10
    with app.app_context():
        from app.models.position import DevicePositionCurrent
        cur = DevicePositionCurrent.query.filter_by(device_id=observe_world['dev']).first()
        assert cur is not None and cur.mode == 'outdoor'


def test_observe_unknown_sn_404(app, observe_world):
    with app.test_client() as c:
        r = c.post('/internal/positioning/observe', headers=INT, json={'sn': 'NOPE', 'kind': 'gps', 'points': []})
        assert r.status_code == 404
