"""terminal_sessions 表 + 模型 — Spec B S6.2."""
def test_terminal_sessions_table(app):
    from sqlalchemy import inspect
    from app.extensions import db as _db
    with app.app_context():
        insp = inspect(_db.engine)
        assert insp.has_table('terminal_sessions')
        cols = {c['name'] for c in insp.get_columns('terminal_sessions')}
        assert {'id', 'sn', 'device_id', 'personnel_id', 'token',
                'login_at', 'logout_at', 'last_seen_at', 'status'}.issubset(cols)
        idx = {i['name'] for i in insp.get_indexes('terminal_sessions')}
        assert 'uq_terminal_sessions_active_device' in idx


def test_model_importable(app):
    from app.models import TerminalSession
    assert TerminalSession.__tablename__ == 'terminal_sessions'
