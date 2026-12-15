"""Questions au référentiel (rôle P3 + P2, GraphRAG).

PROVISOIRE : sans LLM ni graphe, on ne répond qu'aux questions sur les accords
fournisseurs, à partir du référentiel. Tout le reste renvoie trouve=False :
c'est le comportement attendu quand aucune source ne couvre la question (test T04).
P3 remplace `repondre` par : outils graphe (P2) -> LLM -> réponse + sources.
"""
from app import schemas
from app.services import referentiel

MOTS_ACCORD = ("accord", "remise", "fournisseur")


def repondre(question: str) -> schemas.AskResponse:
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
