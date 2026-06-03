"""live_pos / presence 归属随登录会话 — Spec B S6.2/3."""
import pytest
from datetime import datetime, timezone
from app.extensions import db as _db
from app.models import Project, Department, Personnel, Device, DeviceBinding
from app.models.position import DevicePositionCurrent


@pytest.fixture()
def attr_world(app):
    with app.app_context():
        proj = Project(name='__attr_proj__', code='__attr_proj__'); _db.session.add(proj); _db.session.flush()
        dep = Department(project_id=proj.id, name='__attr_dep__'); _db.session.add(dep); _db.session.flush()
        dev = Device(name='__attr_dev__', device_type='对讲机', status='online', project_id=proj.id, sn='SNATTR')
        _db.session.add(dev); _db.session.flush()
        a = Personnel(name='__attr_A__', department_id=dep.id, project_id=proj.id)
        b = Personnel(name='__attr_B__', department_id=dep.id, project_id=proj.id)
        _db.session.add_all([a, b]); _db.session.flush()
        _db.session.add(DeviceBinding(personnel_id=a.id, device_id=dev.id))  # 预设绑定 A
        # device 有室内位置
        _db.session.add(DevicePositionCurrent(device_id=dev.id, project_id=proj.id,
                        ts=datetime.now(timezone.utc),
                        mode='indoor', source='test', area_id=None, floor_id=None,
                        indoor_x=1.0, indoor_y=2.0))
        _db.session.commit()
        ids = {'sn': 'SNATTR', 'device_id': dev.id, 'a': a.id, 'b': b.id}
        yield ids
        from app.models.terminal_session import TerminalSession
        TerminalSession.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        DevicePositionCurrent.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        DeviceBinding.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        Device.query.filter_by(id=dev.id).delete()
        Personnel.query.filter(Personnel.id.in_([ids['a'], ids['b']])).delete(synchronize_session=False)
        Department.query.filter_by(id=dep.id).delete()
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_live_pos_to_preset_when_no_session(app, attr_world):
    from app.routes.personnel import _attach_live_pos
    with app.app_context():
        rows = [{'id': attr_world['a']}, {'id': attr_world['b']}]
        _attach_live_pos(rows)
        a_row = next(r for r in rows if r['id'] == attr_world['a'])
        b_row = next(r for r in rows if r['id'] == attr_world['b'])
        assert a_row.get('live_pos') and a_row['live_pos']['indoor_pos_x'] == 1.0   # 预设归 A
        assert not b_row.get('live_pos')


def test_live_pos_follows_login_session(app, attr_world):
    from app.services import terminal_identity as ti
    from app.routes.personnel import _attach_live_pos
    with app.app_context():
        ti.open_session(sn=attr_world['sn'], device_id=attr_world['device_id'],
                        personnel_id=attr_world['b'], token='tk')
        rows = [{'id': attr_world['a']}, {'id': attr_world['b']}]
        _attach_live_pos(rows)
        a_row = next(r for r in rows if r['id'] == attr_world['a'])
        b_row = next(r for r in rows if r['id'] == attr_world['b'])
        assert b_row.get('live_pos') and b_row['live_pos']['indoor_pos_x'] == 1.0   # 登录会话夺走 → B
        assert not a_row.get('live_pos')
