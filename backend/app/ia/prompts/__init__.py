"""Prompts des agents (P3), stockés en fichiers texte : app/ia/prompts/<nom>.txt.

Modifier un prompt = modifier un fichier .txt, sans toucher au code Python.
"""
import re
from functools import lru_cache
from pathlib import Path

_DIR = Path(__file__).resolve().parent
_NOM_VALIDE = re.compile(r"[a-z0-9_]+")


@lru_cache(maxsize=None)
def load_prompt(name: str) -> str:
    """Lit prompts/<name>.txt. ValueError si le nom est invalide, FileNotFoundError si absent."""
    if not _NOM_VALIDE.fullmatch(name or ""):
        raise ValueError(f"Nom de prompt invalide : {name!r}")
    path = _DIR / f"{name}.txt"
    if not path.is_file():
        raise FileNotFoundError(f"Prompt introuvable : {path.name}")
    return path.read_text(encoding="utf-8").strip()
