"""Personnel 终端登录凭证 — Spec B S6.2 (auth-model 修订)."""
def test_terminal_password_roundtrip():
    from app.models import Personnel
    p = Personnel(name='__cred_x__', department_id=1)
    assert p.check_terminal_password('secret') is False   # 未设密码
    p.set_terminal_password('secret')
    assert p.terminal_password_hash and p.terminal_password_hash != 'secret'
    assert p.check_terminal_password('secret') is True
    assert p.check_terminal_password('wrong') is False


def test_terminal_cred_columns_and_index(app):
    from sqlalchemy import inspect
    from app.extensions import db as _db
    with app.app_context():
        insp = inspect(_db.engine)
        cols = {c['name'] for c in insp.get_columns('personnel')}
        assert {'terminal_username', 'terminal_password_hash'}.issubset(cols)
        idx = {i['name'] for i in insp.get_indexes('personnel')}
        assert 'uq_personnel_terminal_username' in idx


def test_to_dict_exposes_username_not_hash(app):
    from app.models import Personnel
    with app.app_context():
        p = Personnel(name='__cred_y__', department_id=1)
        p.terminal_username = 'guard007'
        p.set_terminal_password('pw')
        d = p.to_dict()
        assert d.get('terminal_username') == 'guard007'
        assert d.get('terminal_login_enabled') is True
        assert 'terminal_password_hash' not in d
