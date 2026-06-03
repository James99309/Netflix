"""内部终端 API — Spec B S6.2."""
import pytest
from app.extensions import db as _db
from app.models import Project, Department, Personnel, Device

from app.routes.internal_terminal import _INTERNAL_TOKEN as _IT
INT = {"X-Internal-Token": _IT}


@pytest.fixture()
def login_world(app):
    with app.app_context():
        proj = Project(name='__lg_proj__', code='__lg_proj__'); _db.session.add(proj); _db.session.flush()
        dep = Department(project_id=proj.id, name='__lg_dep__'); _db.session.add(dep); _db.session.flush()
        dev = Device(name='__lg_dev__', device_type='对讲机', status='offline', project_id=proj.id, sn='SNLOGIN')
        _db.session.add(dev); _db.session.flush()
        p = Personnel(name='张三', department_id=dep.id, project_id=proj.id, employee_id='G007')
        p.terminal_username = 'guard1'; p.set_terminal_password('pw')
        _db.session.add(p); _db.session.commit()
        ids = {'sn': 'SNLOGIN', 'device_id': dev.id, 'pid': p.id}
        yield ids
        from app.models.terminal_session import TerminalSession
        TerminalSession.query.filter_by(device_id=dev.id).delete(synchronize_session=False)
        Device.query.filter_by(id=dev.id).delete()
        Personnel.query.filter_by(id=p.id).delete()
        Department.query.filter_by(id=dep.id).delete()
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def test_login_requires_internal_token(app, login_world):
    with app.test_client() as c:
        r = c.post('/internal/terminal/login', json={'sn': 'SNLOGIN', 'username': 'guard1', 'password': 'pw'})
        assert r.status_code == 401


def test_login_unknown_sn_404(app, login_world):
    with app.test_client() as c:
        r = c.post('/internal/terminal/login', headers=INT, json={'sn': 'NOPE', 'username': 'x', 'password': 'y'})
        assert r.status_code == 404
        assert r.get_json()['message'] == 'device_not_registered'


def test_login_bad_password_401(app, login_world):
    with app.test_client() as c:
        r = c.post('/internal/terminal/login', headers=INT, json={'sn': 'SNLOGIN', 'username': 'guard1', 'password': 'WRONG'})
        assert r.status_code == 401


def test_login_success_opens_session(app, login_world):
    with app.test_client() as c:
        r = c.post('/internal/terminal/login', headers=INT, json={'sn': 'SNLOGIN', 'username': 'guard1', 'password': 'pw'})
        assert r.status_code == 200
        d = r.get_json()['data']
        assert d['token'].startswith('tk-')
        assert d['user_info']['real_name'] == '张三'
        assert d['user_info']['job_number'] == 'G007'
    with app.app_context():
        from app.services.terminal_identity import resolve_personnel_for_device
        assert resolve_personnel_for_device(login_world['device_id']) == login_world['pid']


def test_user_info_after_login(app, login_world):
    with app.test_client() as c:
        c.post('/internal/terminal/login', headers=INT, json={'sn': 'SNLOGIN', 'username': 'guard1', 'password': 'pw'})
        r = c.get('/internal/terminal/user-info', headers=INT, query_string={'sn': 'SNLOGIN'})
        assert r.status_code == 200
        assert r.get_json()['data']['real_name'] == '张三'


def test_session_offline_closes(app, login_world):
    with app.test_client() as c:
        c.post('/internal/terminal/login', headers=INT, json={'sn': 'SNLOGIN', 'username': 'guard1', 'password': 'pw'})
        r = c.post('/internal/terminal/session', headers=INT, json={'sn': 'SNLOGIN', 'kind': 'offline'})
        assert r.status_code == 200
    with app.app_context():
        from app.services.terminal_identity import resolve_personnel_for_device
        # 会话已关 → 无预设 binding → None
        assert resolve_personnel_for_device(login_world['device_id']) is None
