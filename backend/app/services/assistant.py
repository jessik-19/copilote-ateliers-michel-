"""Questions au référentiel et extraction des notes (rôle P3, branché sur le graphe de P2).

- repondre(question) : GraphRAG (graphe Neo4j de P2 -> LLM -> réponse + sources) quand
  GRAPHRAG_ACTIF=1. Sinon, comportement provisoire de P4 (accords seulement), inchangé :
  les tests de P4 restent verts sans clé ni accès au graphe.
- extraire_note(note) : note de chantier -> fiche structurée (P3-02) + pré-devis possible.
  Pas encore de route : à brancher par P4 (voir app/ia/README.md).
"""
import os

from app import schemas
from app.services import referentiel

MOTS_ACCORD = ("accord", "remise", "fournisseur")
_VRAI = ("1", "true", "yes", "oui", "on")


def graphrag_actif() -> bool:
    return os.getenv("GRAPHRAG_ACTIF", "").strip().lower() in _VRAI


def repondre(question: str) -> schemas.AskResponse:
    if not graphrag_actif():
        return _repondre_provisoire(question)
    from app.ia import graphrag

    try:
        moteur = graphrag.get_engine()
    except (KeyError, RuntimeError, OSError, ValueError):  # variables d'environnement absentes, etc.
        return schemas.AskResponse(trouve=False, reponse=graphrag.INDISPONIBLE, sources=[], origine="graphrag")
    return moteur.repondre(question)


def extraire_note(note: str) -> dict:
    """Note libre -> {"fiche": fiche structurée, "preview": {"pret", "requete", "bloquants", ...}}.

    Lève app.ia.extraction.ExtractionError (attributs `code` et message) en cas d'échec contrôlé.
    """
    from app.ia.extraction import extract_chantier_note, to_quote_request

    fiche = extract_chantier_note(note)
    return {"fiche": fiche, "preview": to_quote_request(fiche)}


def _repondre_provisoire(question: str) -> schemas.AskResponse:
    """Version provisoire de P4 : sans LLM ni graphe, seulement les accords fournisseurs.
    Tout le reste renvoie trouve=False (comportement attendu sans source, test T04)."""
    q = question.lower()
    if any(mot in q for mot in MOTS_ACCORD):
        actifs = [a for a in referentiel.get_accords() if a.actif]
        texte = ", ".join(
            f"{a.fournisseur} ({a.remise_pct} % jusqu'au {a.date_fin:%d/%m/%Y})" for a in actifs)
        return schemas.AskResponse(
            trouve=True,
            reponse=f"Accords actifs : {texte}.",
            sources=[schemas.Source(code="Accords_Fournisseurs", libelle="Accords fournisseurs",
                                    reference="referentiels-ateliers-michel.xlsx")],
            origine="provisoire",
        )
    return schemas.AskResponse(
        trouve=False,
        reponse="Je n'ai pas de source dans le référentiel pour répondre à cette question.",
        sources=[],
        origine="provisoire",
    )
