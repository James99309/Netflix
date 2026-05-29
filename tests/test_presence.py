"""RTP 定位分布 - 后端测试."""
import pytest
from datetime import datetime, timedelta, timezone

from app.extensions import db as _db
from app.models import AreaPresenceSnapshot


def test_table_created(app):
    """app 启动后, area_presence_snapshots 表存在且字段齐."""
    from sqlalchemy import inspect
    with app.app_context():
        insp = inspect(_db.engine)
        assert insp.has_table('area_presence_snapshots'), 'table not created'
        cols = {c['name'] for c in insp.get_columns('area_presence_snapshots')}
        assert {'id', 'project_id', 'area_id', 'ts', 'online_count', 'created_at'}.issubset(cols)
        idx_names = {i['name'] for i in insp.get_indexes('area_presence_snapshots')}
        assert 'idx_aps_proj_ts' in idx_names, 'expected index missing'


from app.utils.geo import point_in_polygon


def test_point_in_polygon_inside():
    poly = [[0, 0], [10, 0], [10, 10], [0, 10]]   # 边长 10 正方形
    assert point_in_polygon(5, 5, poly) is True


def test_point_in_polygon_outside():
    poly = [[0, 0], [10, 0], [10, 10], [0, 10]]
    assert point_in_polygon(11, 5, poly) is False
    assert point_in_polygon(-1, 5, poly) is False
    assert point_in_polygon(5, 11, poly) is False


def test_point_in_polygon_empty():
    assert point_in_polygon(5, 5, None) is False
    assert point_in_polygon(5, 5, []) is False
    assert point_in_polygon(5, 5, [[0, 0], [1, 0]]) is False  # < 3 点


def test_point_in_polygon_concave():
    # L 形 (有内凹)
    poly = [[0, 0], [10, 0], [10, 5], [5, 5], [5, 10], [0, 10]]
    assert point_in_polygon(2, 2, poly) is True
    assert point_in_polygon(7, 7, poly) is False   # 凹陷处


from app.services.presence_calculator import (
    is_personnel_online, assign_personnel_area,
    compute_area_online_counts, compute_project_presence,
)


def test_is_personnel_online_no_binding(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel
        p5 = Personnel.query.get(presence_fixture['personnel_ids'][4])
        assert is_personnel_online(p5) is False


def test_is_personnel_online_offline_device(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel
        p4 = Personnel.query.get(presence_fixture['personnel_ids'][3])
        assert is_personnel_online(p4) is False


def test_is_personnel_online_online_device(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel
        for idx in [0, 1, 2]:
            p = Personnel.query.get(presence_fixture['personnel_ids'][idx])
            assert is_personnel_online(p) is True, f'p{idx+1} should be online'


def test_assign_area_indoor(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel, Area
        p1 = Personnel.query.get(presence_fixture['personnel_ids'][0])
        areas = Area.query.filter_by(project_id=presence_fixture['project_id']).all()
        assert assign_personnel_area(p1, areas) == presence_fixture['a1_id']


def test_assign_area_outdoor_in_polygon(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel, Area
        p2 = Personnel.query.get(presence_fixture['personnel_ids'][1])
        areas = Area.query.filter_by(project_id=presence_fixture['project_id']).all()
        assert assign_personnel_area(p2, areas) == presence_fixture['a2_id']


def test_assign_area_outdoor_no_polygon(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel, Area
        p3 = Personnel.query.get(presence_fixture['personnel_ids'][2])
        areas = Area.query.filter_by(project_id=presence_fixture['project_id']).all()
        assert assign_personnel_area(p3, areas) is None  # 落 NULL = 室外


def test_assign_area_no_binding(presence_fixture, app):
    with app.app_context():
        from app.models import Personnel, Area
        p5 = Personnel.query.get(presence_fixture['personnel_ids'][4])
        areas = Area.query.filter_by(project_id=presence_fixture['project_id']).all()
        assert assign_personnel_area(p5, areas) is None


def test_compute_area_online_counts(presence_fixture, app):
    with app.app_context():
        counts = compute_area_online_counts(presence_fixture['project_id'])
        # 期望: a1=1 (p1), a2=1 (p2), None=1 (p3); p4 offline 不计, p5 无 binding 不计
        assert counts.get(presence_fixture['a1_id']) == 1
        assert counts.get(presence_fixture['a2_id']) == 1
        assert counts.get(None) == 1


def test_compute_project_presence_overview(presence_fixture, app):
    with app.app_context():
        result = compute_project_presence(presence_fixture['project_id'])
        # p1/p2/p3 在线, p4/p5 离线
        assert result['overview']['online'] == 3
        assert result['overview']['offline'] == 2
