"""terminal_identity 登录会话 + 归属解析 — Spec B S6.2."""
import pytest
from app.extensions import db as _db
from app.models import Project, Department, Personnel, Device, DeviceBinding


@pytest.fixture()
def ti_world(app):
    """造 project+dept + 1 device(sn) + 2 personnel + 预设 binding(A). 返回 ids. 测试后清理."""
    with app.app_context():
        proj = Project(name='__ti_proj__', code='__ti_proj__'); _db.session.add(proj); _db.session.flush()
        dep = Department(project_id=proj.id, name='__ti_dep__'); _db.session.add(dep); _db.session.flush()
        dev = Device(name='__ti_dev__', device_type='对讲机', status='online', project_id=proj.id, sn='SNTI1')
        _db.session.add(dev); _db.session.flush()
        a = Personnel(name='__ti_A__', department_id=dep.id, project_id=proj.id)
        b = Personnel(name='__ti_B__', department_id=dep.id, project_id=proj.id)
        _db.session.add_all([a, b]); _db.session.flush()
        _db.session.add(DeviceBinding(personnel_id=a.id, device_id=dev.id))  # 预设绑定 A
        _db.session.commit()
        ids = {'device_id': dev.id, 'a': a.id, 'b': b.id, 'sn': 'SNTI1',
               'proj': proj.id, 'dep': dep.id}
        yield ids
        # cleanup
        from app.models import TerminalSession
        TerminalSession.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        DeviceBinding.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        Device.query.filter_by(id=dev.id).delete()
        Personnel.query.filter(Personnel.id.in_([a.id, b.id])).delete(synchronize_session=False)
        Department.query.filter_by(id=dep.id).delete()
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_resolve_prefers_active_session(app, ti_world):
    from app.services import terminal_identity as ti
    with app.app_context():
        ti.open_session(sn=ti_world['sn'], device_id=ti_world['device_id'],
                        personnel_id=ti_world['b'], token='tk')
        assert ti.resolve_personnel_for_device(ti_world['device_id']) == ti_world['b']


def test_resolve_falls_back_to_binding(app, ti_world):
    from app.services import terminal_identity as ti
    with app.app_context():
        assert ti.resolve_personnel_for_device(ti_world['device_id']) == ti_world['a']


def test_close_session_reverts(app, ti_world):
    from app.services import terminal_identity as ti
    with app.app_context():
        ti.open_session(sn=ti_world['sn'], device_id=ti_world['device_id'],
                        personnel_id=ti_world['b'], token='tk')
        ti.close_session(sn=ti_world['sn'])
        assert ti.resolve_personnel_for_device(ti_world['device_id']) == ti_world['a']


def test_device_id_by_sn(app, ti_world):
    from app.services import terminal_identity as ti
    with app.app_context():
        assert ti.device_id_by_sn('SNTI1') == ti_world['device_id']
        assert ti.device_id_by_sn('NOPE') is None
