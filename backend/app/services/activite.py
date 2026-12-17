"""Activité de Bruno : devis et indicateurs (rôle P1).

Source : la base PostgreSQL (Supabase) chargée par scripts/load_sql.py.
Sans DATABASE_URL (tests, CI) ou si la base ne répond pas, on lit les devis nettoyés
de data/clean/devis.csv : les chiffres sont les mêmes, seule `origine` change.

Définitions des indicateurs (validées par P1) :
- devis en cours        = statut « en attente »
- taux de transformation = signés / (signés + perdus + en attente). Un devis en attente
  n'est pas encore signé : l'exclure gonflerait le taux (81,1 % au lieu de 44,8 %).
  Les devis « à refaire » et « inconnu » sont exclus : on ne sait pas comment ils ont fini.
- devis sans réponse    = statut « en attente » et date du devis antérieure de plus de 10 jours
  (la table n'a pas de date d'envoi distincte : on prend la date du devis)
"""
import os
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

import logging

import pandas as pd
import psycopg

from app import db, schemas

logger = logging.getLogger("copilote")

REPO_ROOT = Path(__file__).resolve().parents[3]
DEVIS_CSV = REPO_ROOT / "data" / "clean" / "devis.csv"


class DonneesIndisponibles(Exception):
    """Le fichier des devis est introuvable ou illisible."""


SQL_DEVIS = """
SELECT d.numero, c.nom AS client, d.ville, d.date_devis, d.montant_ht, d.taux_tva,
       d.statut, d.nb_relances, d.remarque
FROM devis d JOIN client c ON c.id = d.client_id;
"""


def _lire_sql() -> pd.DataFrame:
    """Devis lus dans PostgreSQL, avec les mêmes colonnes que data/clean/devis.csv."""
    with db.curseur() as cur:
        cur.execute(SQL_DEVIS)
        colonnes = [col.name for col in cur.description]
        devis = pd.DataFrame(cur.fetchall(), columns=colonnes)
    devis["date_devis"] = pd.to_datetime(devis["date_devis"])
    devis["montant_ht"] = devis["montant_ht"].astype(float)
    return devis


def _lire_csv() -> pd.DataFrame:
    """Devis lus dans le fichier nettoyé (secours sans base)."""
    chemin = Path(os.getenv("DEVIS_PATH", DEVIS_CSV))
    if not chemin.exists():
        raise DonneesIndisponibles(f"Devis introuvables : {chemin}")
    return pd.read_csv(chemin, parse_dates=["date_devis"])


@lru_cache(maxsize=1)
def _charger_devis() -> tuple[pd.DataFrame, str]:
    """Renvoie (devis, origine) : origine vaut "sql" ou "csv".

    Les données de Bruno ne changent pas pendant que l'API tourne : on les lit une fois.
    """
    devis, origine = None, "csv"
    if db.est_configuree():
        try:
            devis, origine = _lire_sql(), "sql"
        except psycopg.Error:
            logger.exception("Base SQL injoignable : lecture de data/clean/devis.csv")
    if devis is None:
        devis = _lire_csv()
    devis["statut"] = devis["statut"].fillna("inconnu")
    return devis, origine


def taux_transformation(nb_signes: int, nb_decides: int) -> Decimal:
    """Pourcentage de signés parmi les devis signés, perdus ou en attente (1 décimale).

    >>> taux_transformation(30, 67)
    Decimal('44.8')
    """
    if nb_decides == 0:
        return Decimal(0)
    return (Decimal(100 * nb_signes) / Decimal(nb_decides)).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP)


def _montant(serie: pd.Series) -> Decimal:
    """Somme une colonne de montants et l'arrondit au centime.

    Args:
        serie: colonne de montants HT (pandas).

    Returns:
        La somme en Decimal, avec deux décimales.
    """
    return Decimal(str(round(float(serie.sum()), 2))).quantize(Decimal("0.01"))


def get_kpis() -> schemas.KpisResponse:
    """Calcule les indicateurs du tableau de bord (route GET /kpis).

    Les devis sont lus dans Supabase, ou dans data/clean/devis.csv si la base
    ne répond pas. Taux de transformation = signés / (signés + perdus + en attente).

    Returns:
        Les KPI : devis en cours, montant en cours HT, taux de transformation,
        CA signé HT, nombre de devis et origine des données (« sql » ou « csv »).
    """
    devis, origine = _charger_devis()
    en_attente = devis[devis["statut"] == "en attente"]
    signes = devis[devis["statut"] == "signé"]
    perdus = devis[devis["statut"] == "perdu"]
    taux = taux_transformation(len(signes), len(signes) + len(perdus) + len(en_attente))
    annees = sorted(devis["date_devis"].dt.year.dropna().astype(int).unique())
    return schemas.KpisResponse(
        devis_en_cours=len(en_attente),
        montant_en_cours_ht=_montant(en_attente["montant_ht"]),
        taux_transformation_pct=taux,
        ca_signe_ht=_montant(signes["montant_ht"]),
        nb_devis=len(devis),
        periode="-".join(str(a) for a in (annees[:1] + annees[-1:] if len(annees) > 1 else annees)) or "—",
        origine=origine,
    )


def get_devis_sans_reponse(aujourd_hui: date, jours: int = 10) -> list[dict]:
    """Devis en attente depuis plus de `jours` jours, du plus ancien au plus récent.

    Format : [{"numero": "D2026-002", "client": "...", "date_envoi": date}].
    """
    devis, _ = _charger_devis()
    limite = pd.Timestamp(aujourd_hui - timedelta(days=jours))
    anciens = devis[(devis["statut"] == "en attente") & (devis["date_devis"] < limite)]
    anciens = anciens.sort_values("date_devis")
    return [
        {"numero": r.numero, "client": r.client, "date_envoi": r.date_devis.date()}
        for r in anciens.itertuples()
    ]
