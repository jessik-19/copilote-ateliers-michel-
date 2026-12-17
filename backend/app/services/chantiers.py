"""Chantiers (poses) de la semaine, lus dans le planning nettoyé par P1 : data/clean/poses.csv.

La semaine s'écrit « S49 » (numéro de semaine, comme dans le planning de Bruno).
"""
import os
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import pandas as pd

from app import schemas
from app.services.activite import REPO_ROOT, DonneesIndisponibles

POSES_CSV = REPO_ROOT / "data" / "clean" / "poses.csv"
SEMAINE_REGEX = r"^S([1-9]|[1-4][0-9]|5[0-3])$"
ORDRE_JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6}


@lru_cache(maxsize=1)
def _charger_poses() -> pd.DataFrame:
    chemin = Path(os.getenv("POSES_PATH", POSES_CSV))
    if not chemin.exists():
        raise DonneesIndisponibles(f"Planning des poses introuvable : {chemin}")
    return pd.read_csv(chemin, dtype=str).fillna("")


def semaine_de(jour: date) -> str:
    return f"S{jour.isocalendar().week}"


def _texte(valeur: str) -> str:
    return valeur.strip() or "—"


def get_chantiers(semaine: str) -> list[schemas.Chantier]:
    """Poses prévues la semaine donnée, du lundi au vendredi. Liste vide si rien n'est prévu."""
    poses = _charger_poses()
    poses = poses[poses["semaine"].str.strip().str.upper() == semaine.upper()]
    lignes = sorted(poses.itertuples(), key=lambda r: ORDRE_JOURS.get(r.jour.strip().lower(), 9))
    return [
        schemas.Chantier(
            jour=_texte(r.jour), equipe=_texte(r.equipe), client=_texte(r.client),
            adresse=_texte(r.adresse), ouvrage=_texte(r.ouvrage),
            heures_prevues=Decimal(r.heures_prevues) if r.heures_prevues.strip() else None,
        )
        for r in lignes
    ]
