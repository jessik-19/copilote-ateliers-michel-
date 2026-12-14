"""Accès au référentiel de Bruno (produits, règles RGE/TVA, accords fournisseurs).

Source PROVISOIRE : on lit directement data/raw/referentiels-ateliers-michel.xlsx.
Quand le graphe Neo4j de P2 est chargé, seules les fonctions publiques de ce module
changent d'implémentation (requêtes Cypher) : les routes et le calcul du prix ne bougent pas.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PATH = REPO_ROOT / "data" / "raw" / "referentiels-ateliers-michel.xlsx"


class ReferentielError(Exception):
    """Le référentiel est introuvable ou illisible."""


@dataclass(frozen=True)
class Produit:
    ref: str
    categorie: str
    fournisseur: str
    designation: str
    prix_vente_ht: Decimal
    temps_pose_h: Decimal
    taux_horaire_ht: Decimal
    performance: Decimal | None  # Uw, Ud ou Delta R selon la catégorie
    source: str


@dataclass(frozen=True)
class Regle:
    code: str
    libelle: str
    taux_tva_pct: Decimal
    majoration_pose_pct: Decimal
    mention: str
    source: str


@dataclass(frozen=True)
class Accord:
    fournisseur: str
    actif: bool
    remise_pct: Decimal
    date_fin: date | None


def parse_nombre(valeur) -> Decimal | None:
    """'1 470,00 €' -> 1470.00 ; '2,5 h' -> 2.5 ; '5,5%' -> 5.5 ; vide -> None."""
    if valeur is None or (isinstance(valeur, float) and math.isnan(valeur)):
        return None
    if isinstance(valeur, (int, float)):
        return Decimal(str(valeur))
    texte = re.sub(r"[^\d,.\-]", "", str(valeur)).replace(",", ".")
    if texte in ("", ".", "-"):
        return None
    return Decimal(texte)


def _chemin() -> Path:
    return Path(os.getenv("REFERENTIEL_PATH", DEFAULT_PATH))


@lru_cache(maxsize=1)
def _charger() -> tuple[dict[str, Produit], dict[str, Regle], dict[str, Accord]]:
    chemin = _chemin()
    if not chemin.exists():
        raise ReferentielError(f"Référentiel introuvable : {chemin}")
    classeur = pd.ExcelFile(chemin)

    produits = {}
    for r in pd.read_excel(classeur, sheet_name="Grille_Tarifs_Fournisseurs").to_dict("records"):
        produits[r["Ref_Produit"]] = Produit(
            ref=r["Ref_Produit"],
            categorie=r["Categorie"],
            fournisseur=r["Fournisseur"],
            designation=r["Designation"],
            prix_vente_ht=parse_nombre(r["Prix_Vente_Base_HT"]),
            temps_pose_h=parse_nombre(r["Temps_Pose_Heures"]),
            taux_horaire_ht=parse_nombre(r["Taux_Horaire_Pose_HT"]),
            performance=parse_nombre(r["Coef_Uw_Thermique"]),
            source=r["Source_Catalogue"],
        )

    regles = {}
    for r in pd.read_excel(classeur, sheet_name="Regles_RGE_2026").to_dict("records"):
        regles[r["Code_Regle"]] = Regle(
            code=r["Code_Regle"],
            libelle=r["Categorie_Regle"],
            taux_tva_pct=parse_nombre(r["Taux_TVA_Applicable"]),
            majoration_pose_pct=parse_nombre(r["Majoration_Temps_Pose_Pct"]) or Decimal("0"),
            mention=r["Mention_Obligatoire_Devis"],
            source=r["Source_Reglementaire"],
        )

    accords = {}
    for r in pd.read_excel(classeur, sheet_name="Accords_Fournisseurs").to_dict("records"):
        fin = pd.to_datetime(r["Date_Fin_Accord"], errors="coerce")
        accords[r["Fournisseur"]] = Accord(
            fournisseur=r["Fournisseur"],
            actif=str(r["Accord_Actif"]).strip().lower() == "oui",
            remise_pct=parse_nombre(r["Remise_Negociee_Pct"]) or Decimal("0"),
            date_fin=None if pd.isna(fin) else fin.date(),
        )
    return produits, regles, accords


def est_disponible() -> bool:
    try:
        _charger()
        return True
    except Exception:
        return False


def get_produit(ref: str) -> Produit | None:
    return _charger()[0].get(ref.strip().upper())


def get_regle(code: str) -> Regle:
    return _charger()[1][code]


def get_accords() -> list[Accord]:
    return list(_charger()[2].values())


def get_accord(fournisseur: str) -> Accord | None:
    return _charger()[2].get(fournisseur)
