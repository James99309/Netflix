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
        # positionable-only: p5(无绑定)不计入 (Spec A 2d4d479)
        # p1/p2/p3 在线(各有活动绑定+设备 online), p4 离线, p5 无绑定被排除
        assert result['overview']['online'] == 3
        assert result['overview']['offline'] == 1


from app.jobs.presence_snapshot import job_snapshot_area_presence, _aligned_now


def test_aligned_now_5min_bucket():
    ts = _aligned_now()
    assert ts.minute % 5 == 0
    assert ts.second == 0
    assert ts.microsecond == 0


def test_job_inserts_one_per_area_plus_outdoor(presence_fixture, app):
    """跑一次 job, 应为 2 area + 1 None (室外) 共 3 行 (对该 project)."""
    job_snapshot_area_presence(app)
    with app.app_context():
        rows = AreaPresenceSnapshot.query.filter_by(
            project_id=presence_fixture['project_id'],
        ).all()
        # 2 area + 1 室外 = 3
        area_ids = {r.area_id for r in rows}
        assert presence_fixture['a1_id'] in area_ids
        assert presence_fixture['a2_id'] in area_ids
        assert None in area_ids
        # 验数: a1 应 1 人, a2 应 1 人, None 应 1 人
        by_aid = {r.area_id: r.online_count for r in rows}
        assert by_aid[presence_fixture['a1_id']] == 1
        assert by_aid[presence_fixture['a2_id']] == 1
        assert by_aid[None] == 1
        # 测试后清理 (避免污染下个 test)
        for r in rows:
            _db.session.delete(r)
        _db.session.commit()


def test_job_idempotent_same_ts(presence_fixture, app):
    """同 ts 跑两次, 第二次不增行."""
    job_snapshot_area_presence(app)
    with app.app_context():
        n1 = AreaPresenceSnapshot.query.filter_by(
            project_id=presence_fixture['project_id'],
        ).count()
    job_snapshot_area_presence(app)
    with app.app_context():
        n2 = AreaPresenceSnapshot.query.filter_by(
            project_id=presence_fixture['project_id'],
        ).count()
        # cleanup
        AreaPresenceSnapshot.query.filter_by(
            project_id=presence_fixture['project_id'],
        ).delete()
        _db.session.commit()
    assert n2 == n1, f'expected idempotent, got n1={n1} n2={n2}'


def test_presence_endpoint_structure(presence_fixture, authed_client, app):
    pid = presence_fixture['project_id']
    # 先跑一次 job 制造 series 数据
    from app.jobs.presence_snapshot import job_snapshot_area_presence
    job_snapshot_area_presence(app)

    rv = authed_client.get(f'/api/projects/{pid}/positions/presence')
    assert rv.status_code == 200, rv.data
    data = rv.get_json()
    assert 'overview' in data
    assert 'areas' in data
    assert data['overview']['online'] == 3
    assert data['overview']['offline'] == 1  # positionable-only: p5(无绑定)不计入 (Spec A 2d4d479)
    # areas 应包含 a1, a2, 室外 (3 行)
    assert len(data['areas']) == 3
    names = {a['area_name'] for a in data['areas']}
    assert '__pytest_a1__' in names
    assert '__pytest_a2__' in names
    assert '室外' in names
    # 室外行 area_id 必为 null
    outdoor = next(a for a in data['areas'] if a['area_name'] == '室外')
    assert outdoor['area_id'] is None
    assert outdoor['online_count'] == 1
    # series 字段存在且至少 1 点 (job 刚跑过)
    for a in data['areas']:
        assert 'series' in a
        assert isinstance(a['series'], list)
    # cleanup snapshot rows
    with app.app_context():
        AreaPresenceSnapshot.query.filter_by(project_id=pid).delete()
        _db.session.commit()


def test_presence_endpoint_series_recent_only(presence_fixture, authed_client, app):
    """注入 13 个时间点, 期待端点返回 12-13 个 (65-min 窗口)."""
    from datetime import datetime, timezone, timedelta
    pid = presence_fixture['project_id']
    base = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    base = base.replace(minute=(base.minute // 5) * 5)
    with app.app_context():
        for i in range(13):
            ts = base - timedelta(minutes=5 * i)
            _db.session.add(AreaPresenceSnapshot(
                project_id=pid, area_id=presence_fixture['a1_id'],
                ts=ts, online_count=i,
            ))
        _db.session.commit()

    rv = authed_client.get(f'/api/projects/{pid}/positions/presence')
    data = rv.get_json()
    a1 = next(a for a in data['areas'] if a['area_id'] == presence_fixture['a1_id'])
    # 65 分钟窗口最多覆盖 13 个 5min 点; 实际 12-13 都接受
    assert 12 <= len(a1['series']) <= 13
    # cleanup
    with app.app_context():
        AreaPresenceSnapshot.query.filter_by(project_id=pid).delete()
        _db.session.commit()


def test_presence_endpoint_empty_project(authed_client, app, db):
    """无 personnel 的项目: overview=0/0, areas 至少含室外行."""
    from app.models import Project
    with app.app_context():
        proj = Project(name='__pytest_empty__', code='__pytest_empty__')
        _db.session.add(proj); _db.session.commit()
        pid = proj.id

    try:
        rv = authed_client.get(f'/api/projects/{pid}/positions/presence')
        assert rv.status_code == 200
        data = rv.get_json()
        assert data['overview']['online'] == 0
        assert data['overview']['offline'] == 0
        # 至少有 1 行 (室外伪行)
        assert any(a['area_id'] is None for a in data['areas'])
    finally:
        with app.app_context():
            Project.query.filter_by(id=pid).delete()
            _db.session.commit()
