"""to_db_row 总是含全部空间列 + upsert 切换模式清残留 — Spec B bugfix."""
from datetime import datetime, timezone


def test_to_db_row_always_has_all_spatial_keys():
    from app.positioning.engine.result import DevicePosition, OutdoorPosition
    pos = DevicePosition(device_id=1, ts=datetime.now(timezone.utc), mode='outdoor',
                         source='t', outdoor=OutdoorPosition(lng=1.0, lat=2.0))
    row = pos.to_db_row()
    for k in ('lng', 'lat', 'area_id', 'floor_id', 'indoor_x', 'indoor_y', 'nearest_beacon_id'):
        assert k in row, f'missing {k}'
    assert row['lng'] == 1.0 and row['area_id'] is None and row['floor_id'] is None


def test_to_db_row_indoor_clears_outdoor():
    from app.positioning.engine.result import DevicePosition, IndoorPosition
    pos = DevicePosition(device_id=1, ts=datetime.now(timezone.utc), mode='indoor',
                         source='t', indoor=IndoorPosition(area_id=8, floor_id=18, x=5.0, y=6.0,
                                                           nearest_beacon_id=None))
    row = pos.to_db_row()
    assert row['floor_id'] == 18 and row['indoor_x'] == 5.0
    assert row['lng'] is None and row['lat'] is None


def test_upsert_outdoor_clears_stale_indoor(app):
    """indoor 落点后再 outdoor 落点 → device_position_current 的 floor_id 应被清空."""
    from app.extensions import db as _db
    from app.models import Project, Device
    from app.models.position import DevicePositionCurrent
    from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
    from app.positioning.storage import current_repo
    # Use real floor_id=18, area_id=8 (FK constraints exist on device_position_current)
    with app.app_context():
        proj = Project(name='__stale_proj__', code='__stale_proj__'); _db.session.add(proj); _db.session.flush()
        dev = Device(name='__stale_dev__', device_type='对讲机', project_id=proj.id); _db.session.add(dev); _db.session.commit()
        did = dev.id
        try:
            # 1) indoor 落点 (floor 18 / area 8 — real FK values)
            ip = DevicePosition(device_id=did, project_id=proj.id, ts=datetime.now(timezone.utc),
                                mode='indoor', source='t',
                                indoor=IndoorPosition(area_id=8, floor_id=18, x=5.0, y=6.0))
            current_repo.upsert(ip)
            cur = DevicePositionCurrent.query.filter_by(device_id=did).first()
            assert cur.floor_id == 18
            # 2) outdoor 落点 → 应清空 floor/area/indoor
            op = DevicePosition(device_id=did, project_id=proj.id, ts=datetime.now(timezone.utc),
                                mode='outdoor', source='t', outdoor=OutdoorPosition(lng=120.0, lat=30.0))
            current_repo.upsert(op)
            _db.session.expire_all()
            cur = DevicePositionCurrent.query.filter_by(device_id=did).first()
            assert cur.mode == 'outdoor'
            assert cur.floor_id is None and cur.area_id is None and cur.indoor_x is None, \
                f'stale not cleared: floor={cur.floor_id} area={cur.area_id} x={cur.indoor_x}'
            assert cur.lng == 120.0
        finally:
            DevicePositionCurrent.query.filter_by(device_id=did).delete(synchronize_session=False)
            from sqlalchemy import text
            _db.session.execute(text("DELETE FROM device_positions_ts WHERE device_id=:d"), {"d": did})
            Device.query.filter_by(id=did).delete()
            Project.query.filter_by(id=proj.id).delete()
            _db.session.commit()
