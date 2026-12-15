"""Charge le .env (racine du dépôt puis backend/) pour les tests live.
Les variables déjà définies dans la session ne sont pas écrasées."""
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv absent : les tests live restent ignorés
    load_dotenv = None

if load_dotenv:
    here = Path(__file__).resolve()
    load_dotenv(here.parents[2] / ".env")
    load_dotenv(here.parents[1] / ".env")
