"""Filtres du tableau de bord et chiffre d'affaires par mois (P4, sur les données de P1).

Ce module ne relit pas les fichiers lui-même : il part des devis chargés par
`activite._charger_devis`, qu'ils viennent du CSV ou de Supabase.

Formats de période acceptés :
- « 2026 »     : l'année entière ;
- « 2026-T4 »  : un trimestre (T1 à T4) ;
- « 2026-11 »  : un mois.
La période porte sur la date du devis.
"""
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from app import schemas
from app.services import activite

# Format vérifié par la route (FastAPI renvoie 422 INVALID_INPUT sinon).
PERIODE_REGEX = r"^\d{4}(-T[1-4]|-(0[1-9]|1[0-2]))?$"


def _devis() -> tuple[pd.DataFrame, str]:
    """Devis et origine, quelle que soit la version de `_charger_devis`.

    La version CSV renvoie le tableau seul ; la version Supabase d'Ange renvoie
    (tableau, origine). On accepte les deux pour ne pas dépendre de l'ordre des fusions.
    """
    resultat = activite._charger_devis()
    if isinstance(resultat, tuple):
        return resultat
    return resultat, "csv"


def _taux(nb_signes: int, nb_perdus: int, nb_en_attente: int) -> Decimal:
    """Même définition que GET /kpis sans filtre (celle d'activite.py)."""
    if hasattr(activite, "taux_transformation"):  # version d'Ange : en attente comptés
        return activite.taux_transformation(nb_signes, nb_signes + nb_perdus + nb_en_attente)
    tranches = nb_signes + nb_perdus
    if tranches == 0:
        return Decimal(0)
    return (Decimal(100 * nb_signes) / Decimal(tranches)).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP)


def _montant(serie: pd.Series) -> Decimal:
    return Decimal(str(round(float(serie.sum()), 2))).quantize(Decimal("0.01"))


def filtrer(devis: pd.DataFrame, periode: str | None, client: str | None) -> pd.DataFrame:
    dates = devis["date_devis"]
    if periode:
        annee = int(periode[:4])
        masque = dates.dt.year == annee
        if "-T" in periode:
            masque &= dates.dt.quarter == int(periode[-1])
        elif len(periode) == 7:
            masque &= dates.dt.month == int(periode[5:])
        devis = devis[masque]
    if client:
        cible = client.strip().casefold()
        devis = devis[devis["client"].fillna("").str.strip().str.casefold() == cible]
    return devis


def get_kpis(periode: str | None = None, client: str | None = None) -> schemas.KpisResponse:
    """Indicateurs du tableau de bord, avec filtres facultatifs.

    Sans filtre, c'est exactement la réponse d'activite.get_kpis().
    Un client inconnu ne provoque pas d'erreur : les indicateurs valent 0.
    """
    if not periode and not client:
        return activite.get_kpis()
    tous, origine = _devis()
    devis = filtrer(tous, periode, client)
    en_attente = devis[devis["statut"] == "en attente"]
    signes = devis[devis["statut"] == "signé"]
    perdus = devis[devis["statut"] == "perdu"]
    return schemas.KpisResponse(
        devis_en_cours=len(en_attente),
        montant_en_cours_ht=_montant(en_attente["montant_ht"]),
        taux_transformation_pct=_taux(len(signes), len(perdus), len(en_attente)),
        ca_signe_ht=_montant(signes["montant_ht"]),
        nb_devis=len(devis),
        periode=periode or activite.get_kpis().periode,
        origine=origine,
    )


def get_clients() -> list[str]:
    """Noms des clients présents dans les devis, sans doublon, par ordre alphabétique."""
    devis, _ = _devis()
    noms = {n.strip() for n in devis["client"].dropna() if str(n).strip()}
    return sorted(noms, key=str.casefold)


def get_ca_par_mois(periode: str | None = None, client: str | None = None) -> list[schemas.MoisCA]:
    """Montants HT signés et en attente, par mois de la date du devis.

    Tous les mois entre le premier et le dernier devis sont présents (0 si aucun devis),
    pour que le graphique n'ait pas de trou.
    """
    tous, _ = _devis()
    devis = filtrer(tous, periode, client).dropna(subset=["date_devis"])
    if devis.empty:
        return []
    mois = devis["date_devis"].dt.to_period("M")
    resultat = []
    for m in pd.period_range(mois.min(), mois.max(), freq="M"):
        du_mois = devis[mois == m]
        resultat.append(schemas.MoisCA(
            mois=str(m),
            signe_ht=_montant(du_mois.loc[du_mois["statut"] == "signé", "montant_ht"]),
            en_attente_ht=_montant(du_mois.loc[du_mois["statut"] == "en attente", "montant_ht"]),
        ))
    return resultat


def get_infos_devis() -> dict[str, dict]:
    """Montant HT et nombre de relances par numéro de devis (pour les alertes)."""
    devis, _ = _devis()
    infos = {}
    for r in devis.itertuples():
        relances = getattr(r, "nb_relances", None)
        infos[r.numero] = {
            "montant_ht": None if pd.isna(r.montant_ht) else Decimal(str(r.montant_ht)).quantize(Decimal("0.01")),
            "nb_relances": None if relances is None or pd.isna(relances) else int(relances),
        }
    return infos
