"""Tableau de bord, alertes et brief du matin."""
from datetime import date

from fastapi import APIRouter, Depends

from app import schemas
from app.deps import get_today
from app.services import activite, alerts, brief

router = APIRouter(tags=["Pilotage"])


@router.get("/kpis", response_model=schemas.KpisResponse)
def kpis() -> schemas.KpisResponse:
    """Indicateurs du tableau de bord."""
    return activite.get_kpis()


@router.get("/alerts", response_model=schemas.AlertsResponse)
def lister_alertes(aujourd_hui: date = Depends(get_today)) -> schemas.AlertsResponse:
    """Accords fournisseurs qui expirent et devis sans réponse depuis plus de 10 jours."""
    return alerts.lister(aujourd_hui)


@router.get("/morning-brief", response_model=schemas.MorningBriefResponse)
def morning_brief(aujourd_hui: date = Depends(get_today)) -> schemas.MorningBriefResponse:
    """Synthèse de la journée, générée à la demande."""
    return brief.generer(aujourd_hui)
