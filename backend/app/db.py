"""Connexion à PostgreSQL (Supabase en ligne, base locale en développement).

L'adresse vient de la variable d'environnement DATABASE_URL :
- en local, du fichier .env à la racine du projet (jamais committé) ;
- sur Render, des variables d'environnement du service.

Sans DATABASE_URL (tests, CI), `est_configuree()` renvoie False et les services
gardent leurs valeurs d'exemple.
"""
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import psycopg
from dotenv import load_dotenv

# .env à la racine du dépôt ; ne remplace pas une variable déjà définie (Render).
load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)

DELAI_CONNEXION_S = 5


def est_configuree() -> bool:
    """True si une adresse de base est fournie."""
    return bool(os.getenv("DATABASE_URL"))


@contextmanager
def curseur() -> Iterator[psycopg.Cursor]:
    """Ouvre une connexion courte et renvoie un curseur en lecture.

    Lève psycopg.Error si la base est injoignable : l'appelant décide quoi faire.
    """
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=DELAI_CONNEXION_S) as conn:
        with conn.cursor() as cur:
            yield cur
