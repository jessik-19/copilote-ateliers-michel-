"""Notes de chantier : note libre de Bruno -> fiche structurée prête à chiffrer.

Le LLM n'extrait que ce qui est écrit dans la note (code de P3, app/ia/extraction.py).
Le prix n'est jamais calculé ici : le front envoie ensuite `requete` à POST /quotes/preview,
et Bruno vérifie la fiche avant de chiffrer.
"""
from fastapi import APIRouter

from app import schemas
from app.services import assistant

router = APIRouter(prefix="/notes", tags=["Notes de chantier"])


class ExtractionDesactivee(Exception):
    """L'extraction demande le graphe et le LLM : désactivée tant que GRAPHRAG_ACTIF n'est pas à 1."""


@router.post("/extract", response_model=schemas.NoteExtractResponse,
             responses={422: {"model": schemas.ErrorResponse}, 502: {"model": schemas.ErrorResponse},
                        503: {"model": schemas.ErrorResponse}})
def extraire(demande: schemas.NoteExtractRequest) -> schemas.NoteExtractResponse:
    """Lit une note de chantier et renvoie la fiche, ce qui manque, et la requête de pré-devis."""
    if not assistant.graphrag_actif():
        raise ExtractionDesactivee()
    resultat = assistant.extraire_note(demande.note)
    preview = resultat["preview"]
    return schemas.NoteExtractResponse(
        fiche=resultat["fiche"],
        pret=preview["pret"],
        requete=preview["requete"],
        bloquants=preview["bloquants"],
        a_confirmer=preview["a_confirmer"],
        lignes_exclues=preview["lignes_exclues"],
    )
