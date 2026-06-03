"""Tests for Task 6b: terminal credential fields on Personnel CRUD."""
import pytest
from app.extensions import db as _db
from app.models import Personnel
from app.models.org import Project, Department


@pytest.fixture()
def dep_world(app):
    with app.app_context():
        proj = Project(name='__cr_proj__', code='__cr_proj__')
        _db.session.add(proj)
        _db.session.flush()
        dep = Department(project_id=proj.id, name='__cr_dep__')
        _db.session.add(dep)
        _db.session.commit()
        ids = {'proj': proj.id, 'dep': dep.id}
    yield ids
    with app.app_context():
        Personnel.query.filter_by(department_id=ids['dep']).delete(synchronize_session=False)
        _db.session.commit()
        Department.query.filter_by(id=ids['dep']).delete()
        _db.session.commit()
        Project.query.filter_by(id=ids['proj']).delete()
        _db.session.commit()


def test_create_with_terminal_cred(authed_client, app, dep_world):
    r = authed_client.post('/api/personnel', json={
        'name': 'terminal_zhang',
        'project_id': dep_world['proj'],
        'department_id': dep_world['dep'],
        'terminal_username': 'tguard1', 'terminal_password': 'pw123'})
    assert r.status_code in (200, 201), r.get_data(as_text=True)
    body = r.get_json()
    assert body.get('terminal_username') == 'tguard1'
    assert body.get('terminal_login_enabled') is True
    assert 'terminal_password_hash' not in body
    with app.app_context():
        p = Personnel.query.get(body['id'])
        assert p.check_terminal_password('pw123') is True


def test_create_no_terminal_cred(authed_client, app, dep_world):
    r = authed_client.post('/api/personnel', json={
        'name': 'no_terminal_li',
        'project_id': dep_world['proj'],
        'department_id': dep_world['dep']})
    assert r.status_code in (200, 201), r.get_data(as_text=True)
    body = r.get_json()
    assert body.get('terminal_username') is None
    assert body.get('terminal_login_enabled') is False


def test_duplicate_terminal_username_400(authed_client, app, dep_world):
    a = authed_client.post('/api/personnel', json={
        'name': 'A', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'dupe', 'terminal_password': 'x'})
    assert a.status_code in (200, 201), a.get_data(as_text=True)
    b = authed_client.post('/api/personnel', json={
        'name': 'B', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'dupe', 'terminal_password': 'y'})
    assert b.status_code == 400
    body = b.get_json()
    assert body.get('error') == 'terminal_username_taken'


def test_update_password_optional(authed_client, app, dep_world):
    r = authed_client.post('/api/personnel', json={
        'name': 'C', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'cuser', 'terminal_password': 'first'})
    assert r.status_code in (200, 201), r.get_data(as_text=True)
    pid = r.get_json()['id']
    r2 = authed_client.put(f'/api/personnel/{pid}', json={'terminal_username': 'cuser2'})
    assert r2.status_code == 200, r2.get_data(as_text=True)
    with app.app_context():
        p = Personnel.query.get(pid)
        assert p.terminal_username == 'cuser2'
        assert p.check_terminal_password('first') is True


def test_update_clear_terminal_username(authed_client, app, dep_world):
    r = authed_client.post('/api/personnel', json={
        'name': 'D', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'toremove', 'terminal_password': 'pw'})
    assert r.status_code in (200, 201)
    pid = r.get_json()['id']
    r2 = authed_client.put(f'/api/personnel/{pid}', json={'terminal_username': ''})
    assert r2.status_code == 200
    body = r2.get_json()
    assert body.get('terminal_username') is None


def test_update_set_password(authed_client, app, dep_world):
    r = authed_client.post('/api/personnel', json={
        'name': 'E', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'euser'})
    assert r.status_code in (200, 201)
    pid = r.get_json()['id']
    r2 = authed_client.put(f'/api/personnel/{pid}', json={'terminal_password': 'newpass'})
    assert r2.status_code == 200
    with app.app_context():
        p = Personnel.query.get(pid)
        assert p.check_terminal_password('newpass') is True


def test_update_duplicate_username_400(authed_client, app, dep_world):
    a = authed_client.post('/api/personnel', json={
        'name': 'F', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'taken_user', 'terminal_password': 'pw'})
    assert a.status_code in (200, 201)
    b = authed_client.post('/api/personnel', json={
        'name': 'G', 'project_id': dep_world['proj'], 'department_id': dep_world['dep'],
        'terminal_username': 'other_user', 'terminal_password': 'pw'})
    assert b.status_code in (200, 201)
    pid_b = b.get_json()['id']
    r = authed_client.put(f'/api/personnel/{pid_b}', json={'terminal_username': 'taken_user'})
    assert r.status_code == 400
    assert r.get_json().get('error') == 'terminal_username_taken'
