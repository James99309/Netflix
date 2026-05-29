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
