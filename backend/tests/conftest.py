"""Fixtures communes des tests de l'API.

- Chargement du .env (racine du dépôt puis backend/) pour les tests live P3.
  Les variables déjà définies dans la session ne sont pas écrasées.
  Fait avant d'importer l'application, pour que la config soit visible dès l'import.
- client : TestClient avec la date du jour figée (tests P4).
"""
from datetime import date
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv absent : les tests live restent ignorés
    load_dotenv = None

if load_dotenv:
    _here = Path(__file__).resolve()
    load_dotenv(_here.parents[2] / ".env")
    load_dotenv(_here.parents[1] / ".env")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.deps import get_today  # noqa: E402
from app.main import app  # noqa: E402

AUJOURD_HUI = date(2026, 12, 14)


@pytest.fixture
def client():
    app.dependency_overrides[get_today] = lambda: AUJOURD_HUI
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def sans_base(monkeypatch):
    """Les tests ne dépendent jamais de Supabase : on lit data/clean/devis.csv."""
    from app.services import activite

    monkeypatch.delenv("DATABASE_URL", raising=False)
    activite._charger_devis.cache_clear()
    yield
    activite._charger_devis.cache_clear()
