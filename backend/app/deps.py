"""Dépendances partagées. get_today est remplacée dans les tests pour figer la date."""
from datetime import date


def get_today() -> date:
    return date.today()
