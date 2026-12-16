"""Activité de Bruno : devis et indicateurs (rôle P1).

Source actuelle : les devis nettoyés par P1, dans data/clean/devis.csv.
Quand la base Supabase sera remplie, P1 remplace le corps de `_charger_devis` par une
requête SQL : les fonctions publiques, les routes et le front ne changent pas.

Définitions des indicateurs (à confirmer par P1) :
- devis en cours        = statut « en attente »
- taux de transformation = signés / (signés + perdus) ; les devis en attente,
  « à refaire » ou « inconnu » ne sont pas encore tranchés et n'entrent pas dans le calcul
- devis sans réponse    = statut « en attente » et date du devis antérieure de plus de 10 jours
  (la table n'a pas de date d'envoi distincte : on prend la date du devis)
"""
import os
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

import pandas as pd

from app import schemas

REPO_ROOT = Path(__file__).resolve().parents[3]
DEVIS_CSV = REPO_ROOT / "data" / "clean" / "devis.csv"


class DonneesIndisponibles(Exception):
    """Le fichier des devis est introuvable ou illisible."""


@lru_cache(maxsize=1)
def _charger_devis() -> pd.DataFrame:
    chemin = Path(os.getenv("DEVIS_PATH", DEVIS_CSV))
    if not chemin.exists():
        raise DonneesIndisponibles(f"Devis introuvables : {chemin}")
    devis = pd.read_csv(chemin, parse_dates=["date_devis"])
    devis["statut"] = devis["statut"].fillna("inconnu")
    return devis


def _montant(serie: pd.Series) -> Decimal:
    return Decimal(str(round(float(serie.sum()), 2))).quantize(Decimal("0.01"))


def get_kpis() -> schemas.KpisResponse:
    devis = _charger_devis()
    en_attente = devis[devis["statut"] == "en attente"]
    signes = devis[devis["statut"] == "signé"]
    perdus = devis[devis["statut"] == "perdu"]
    tranches = len(signes) + len(perdus)
    taux = Decimal(0) if tranches == 0 else (
        Decimal(100 * len(signes)) / Decimal(tranches)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    annees = sorted(devis["date_devis"].dt.year.dropna().astype(int).unique())
    return schemas.KpisResponse(
        devis_en_cours=len(en_attente),
        montant_en_cours_ht=_montant(en_attente["montant_ht"]),
        taux_transformation_pct=taux,
        ca_signe_ht=_montant(signes["montant_ht"]),
        nb_devis=len(devis),
        periode="-".join(str(a) for a in (annees[:1] + annees[-1:] if len(annees) > 1 else annees)) or "—",
        origine="csv",
    )


def get_devis_sans_reponse(aujourd_hui: date, jours: int = 10) -> list[dict]:
    """Devis en attente depuis plus de `jours` jours, du plus ancien au plus récent.

    Format : [{"numero": "D2026-002", "client": "...", "date_envoi": date}].
    """
    devis = _charger_devis()
    limite = pd.Timestamp(aujourd_hui - timedelta(days=jours))
    anciens = devis[(devis["statut"] == "en attente") & (devis["date_devis"] < limite)]
    anciens = anciens.sort_values("date_devis")
    return [
        {"numero": r.numero, "client": r.client, "date_envoi": r.date_devis.date()}
        for r in anciens.itertuples()
    ]
