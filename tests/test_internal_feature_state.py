from app.routes.internal_terminal import _INTERNAL_TOKEN as _IT
INT = {"X-Internal-Token": _IT}
def test_feature_state_ok(app):
    with app.test_client() as c:
        r = c.post('/internal/terminal/feature-state', headers=INT,
                   json={'sn': 'SN1', 'features': {'gps_report': True}, 'trigger': 'boot'})
        assert r.status_code == 200 and r.get_json()['code'] == 0
def test_feature_state_requires_token(app):
    with app.test_client() as c:
        r = c.post('/internal/terminal/feature-state', json={'sn': 'SN1'})
        assert r.status_code == 401
