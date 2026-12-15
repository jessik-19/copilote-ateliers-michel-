from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.deps import get_today
from app.main import app

AUJOURD_HUI = date(2026, 12, 14)


@pytest.fixture
def client():
    app.dependency_overrides[get_today] = lambda: AUJOURD_HUI
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()
