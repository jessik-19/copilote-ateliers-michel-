from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.deps import get_today
from app.main import app
from app.services import activite

AUJOURD_HUI = date(2026, 12, 14)


@pytest.fixture
def client():
    app.dependency_overrides[get_today] = lambda: AUJOURD_HUI
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def sans_base(monkeypatch):
    """Les tests ne dépendent jamais de Supabase : on lit data/clean/devis.csv."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    activite._charger_devis.cache_clear()
    yield
    activite._charger_devis.cache_clear()
