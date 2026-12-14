"""Activité de Bruno : devis et indicateurs (rôle P1, PostgreSQL).

PROVISOIRE : valeurs factices tant que les devis nettoyés ne sont pas dans Supabase.
P1 remplace le corps de ces fonctions par des requêtes SQL ; la signature ne change pas.
"""
from datetime import date
from decimal import Decimal

from app import schemas


def get_kpis() -> schemas.KpisResponse:
    # TODO P1 : requêtes de sql/ (devis en cours, montants, taux de transformation).
    return schemas.KpisResponse(
        devis_en_cours=12,
        montant_en_cours_ht=Decimal("48250.00"),
        taux_transformation_pct=Decimal("41.7"),
        ca_signe_ht=Decimal("96420.00"),
        nb_devis=100,
        periode="2026",
        origine="mock",
    )


def get_devis_sans_reponse(aujourd_hui: date, jours: int = 10) -> list[dict]:
    """Devis envoyés depuis plus de `jours` jours sans réponse.

    Format attendu par les alertes : [{"numero": "D2026-002", "client": "...", "date_envoi": date}].
    """
    # TODO P1 : SELECT ... WHERE statut = 'envoyé' AND date_devis < aujourd_hui - jours
    return []
