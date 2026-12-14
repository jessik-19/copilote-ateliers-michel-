"""API du copilote des Ateliers Michel."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Copilote Ateliers Michel",
    description="API du copilote d'atelier de Bruno (données fictives).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à restreindre à l'URL du front avant vendredi
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    """Vérifie que l'API est en ligne."""
    return {"status": "ok"}


# Routes à ajouter (une issue chacune) :
# GET  /dashboard            -> KPI (devis en cours, taux de signature, CA par mois)
# GET  /alerts               -> accords qui expirent, devis sans réponse > 10 jours
# POST /referentiel/ask      -> question en langage naturel, réponse + source (graphe)
# POST /pre-devis            -> notes de chantier -> fiche chiffrée (brouillon)
# POST /pre-devis/{id}/valider -> validation par Bruno (obligatoire avant envoi)
