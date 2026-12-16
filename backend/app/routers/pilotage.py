"""Tableau de bord, alertes et brief du matin."""
from datetime import date

from fastapi import APIRouter, Depends, Query

from app import schemas
from app.deps import get_today
from app.services import alerts, brief, chantiers, tableau

router = APIRouter(tags=["Pilotage"])


PERIODE = Query(None, pattern=tableau.PERIODE_REGEX, examples=["2026-T4"],
                description="2026, 2026-T4 (trimestre) ou 2026-11 (mois), sur la date du devis")
CLIENT = Query(None, max_length=120, description="Nom exact du client (voir GET /clients)")


@router.get("/kpis", response_model=schemas.KpisResponse)
def kpis(periode: str | None = PERIODE, client: str | None = CLIENT) -> schemas.KpisResponse:
    """Indicateurs du tableau de bord, filtrables par période et par client."""
    return tableau.get_kpis(periode, client)


@router.get("/kpis/monthly", response_model=list[schemas.MoisCA])
def kpis_par_mois(periode: str | None = PERIODE, client: str | None = CLIENT) -> list[schemas.MoisCA]:
    """Chiffre d'affaires HT par mois : signé et en attente."""
    return tableau.get_ca_par_mois(periode, client)


@router.get("/clients", response_model=list[str])
def clients() -> list[str]:
    """Noms des clients, pour le filtre du tableau de bord."""
    return tableau.get_clients()


@router.get("/alerts", response_model=schemas.AlertsResponse)
def lister_alertes(aujourd_hui: date = Depends(get_today)) -> schemas.AlertsResponse:
    """Accords fournisseurs qui expirent et devis sans réponse depuis plus de 10 jours."""
    return alerts.lister(aujourd_hui)


@router.get("/morning-brief", response_model=schemas.MorningBriefResponse)
def morning_brief(
    aujourd_hui: date = Depends(get_today),
    semaine: str | None = Query(None, pattern=chantiers.SEMAINE_REGEX, examples=["S49"],
                                description="Semaine des chantiers (par défaut : la semaine en cours)"),
) -> schemas.MorningBriefResponse:
    """Synthèse de la journée, générée à la demande, avec les chantiers de la semaine."""
    return brief.generer(aujourd_hui, semaine)
