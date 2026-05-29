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
