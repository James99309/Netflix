"""Pytest fixtures for Netflex backend tests."""
import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db as _db
from app.models.user import User


TEST_USER_ACCOUNT = "__pytest_user__"
TEST_USER_ID = None  # set after DB setup


@pytest.fixture(scope="session")
def app():
    """Create application for testing, using the real DB (transaction rollback isolation)."""
    flask_app = create_app()
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False
    # Use real DB - we will rollback each test
    return flask_app


@pytest.fixture(scope="session")
def db(app):
    """Session-scoped DB handle; creates test user once."""
    with app.app_context():
        # Ensure test user exists (idempotent)
        user = User.query.filter_by(account=TEST_USER_ACCOUNT).first()
        if not user:
            from werkzeug.security import generate_password_hash
            user = User(
                account=TEST_USER_ACCOUNT,
                password_hash=generate_password_hash("test_pass"),
                realname="pytest",
                role="operator",
            )
            _db.session.add(user)
            _db.session.commit()
        global TEST_USER_ID
        TEST_USER_ID = user.id
        yield _db
        # Cleanup test user after all tests
        User.query.filter_by(account=TEST_USER_ACCOUNT).delete()
        _db.session.commit()


@pytest.fixture()
def authed_client(app, db):
    """Flask test client with a valid JWT for the test user.

    Each test runs in a transaction that is rolled back afterwards
    to keep the DB clean.
    """
    with app.app_context():
        # Clean favorites for test user before each test
        from app.models.favorite import Favorite
        Favorite.query.filter_by(user_id=TEST_USER_ID).delete()
        _db.session.commit()

        token = create_access_token(identity=str(TEST_USER_ID))
        with app.test_client() as client:
            client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {token}"
            yield client

        # Cleanup favorites after each test
        Favorite.query.filter_by(user_id=TEST_USER_ID).delete()
        _db.session.commit()


@pytest.fixture()
def presence_fixture(app, db):
    """造一个完整 project + 2 area (一带 polygon) + 5 personnel + bindings + devices.

    设计:
      P1: 在线 (主绑定 device 在 area1)
      P2: 在线 (主绑定 device GPS 在 area2 polygon 内)
      P3: 在线 (主绑定 device GPS 不在任何 polygon → 室外)
      P4: 离线 (主绑定 device offline)
      P5: 离线 (无 binding)
    """
    from app.models import (
        Project, Department, Area, Personnel, Device, DeviceBinding,
    )

    with app.app_context():
        proj = Project(name='__pytest_proj__', code='__pytest_proj__')
        _db.session.add(proj); _db.session.flush()
        dep = Department(project_id=proj.id, name='__pytest_dep__')
        _db.session.add(dep); _db.session.flush()

        # Area 1: 室内 (无 polygon, 用 area_id 直接归属)
        a1 = Area(project_id=proj.id, name='__pytest_a1__',
                  center_lng=120.0, center_lat=30.0,
                  bounds_sw_lng=119.9, bounds_sw_lat=29.9,
                  bounds_ne_lng=120.1, bounds_ne_lat=30.1)
        # Area 2: 室外 polygon
        a2 = Area(project_id=proj.id, name='__pytest_a2__',
                  center_lng=121.0, center_lat=31.0,
                  bounds_sw_lng=120.9, bounds_sw_lat=30.9,
                  bounds_ne_lng=121.1, bounds_ne_lat=31.1,
                  boundary_polygon=[[120.9, 30.9], [121.1, 30.9], [121.1, 31.1], [120.9, 31.1]])
        _db.session.add_all([a1, a2]); _db.session.flush()

        # Devices (room-scoped)
        d1 = Device(name='__d1__', device_type='对讲机', status='online',
                    project_id=proj.id, area_id=a1.id)             # online in a1
        d2 = Device(name='__d2__', device_type='对讲机', status='online',
                    project_id=proj.id, position_lng=121.0, position_lat=31.0)  # online GPS in a2 polygon
        d3 = Device(name='__d3__', device_type='对讲机', status='online',
                    project_id=proj.id, position_lng=100.0, position_lat=20.0)  # online GPS 不在任何 polygon
        d4 = Device(name='__d4__', device_type='对讲机', status='offline',
                    project_id=proj.id, area_id=a1.id)             # offline
        _db.session.add_all([d1, d2, d3, d4]); _db.session.flush()

        # Personnel
        ps = []
        for i in range(1, 6):
            p = Personnel(name=f'__pytest_p{i}__', department_id=dep.id, project_id=proj.id)
            _db.session.add(p); ps.append(p)
        _db.session.flush()

        # Bindings: p1→d1, p2→d2, p3→d3, p4→d4, p5: none
        for p, d in [(ps[0], d1), (ps[1], d2), (ps[2], d3), (ps[3], d4)]:
            _db.session.add(DeviceBinding(personnel_id=p.id, device_id=d.id))
        _db.session.commit()

        data = {
            'project_id': proj.id,
            'a1_id': a1.id,
            'a2_id': a2.id,
            'personnel_ids': [p.id for p in ps],
            'device_ids': [d.id for d in [d1, d2, d3, d4]],
        }
        yield data

        # Cleanup (delete in dependency order)
        DeviceBinding.query.filter(
            DeviceBinding.personnel_id.in_([p.id for p in ps])
        ).delete(synchronize_session=False)
        for d in [d1, d2, d3, d4]:
            Device.query.filter_by(id=d.id).delete()
        for p in ps:
            Personnel.query.filter_by(id=p.id).delete()
        Area.query.filter_by(project_id=proj.id).delete()
        Department.query.filter_by(id=dep.id).delete()
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()
