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
