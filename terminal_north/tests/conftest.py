import os
os.environ.setdefault("NETFLEX_NORTH_TOKEN", "gw_v1_testtoken")
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from terminal_north.main import create_app
    return TestClient(create_app())


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer gw_v1_testtoken"}
