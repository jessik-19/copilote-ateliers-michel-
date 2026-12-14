"""Pré-devis. Un aperçu à valider par Bruno : l'API n'envoie jamais rien à un client."""
from datetime import date

from fastapi import APIRouter, Depends

from app import schemas
from app.deps import get_today
from app.services import pricing

router = APIRouter(prefix="/quotes", tags=["Pré-devis"])


@router.post("/preview", response_model=schemas.QuotePreviewResponse,
             responses={422: {"model": schemas.ErrorResponse}})
def preview(demande: schemas.QuotePreviewRequest,
            aujourd_hui: date = Depends(get_today)) -> schemas.QuotePreviewResponse:
    """Chiffre les lignes à partir du référentiel. Statut toujours « a_valider »."""
    return pricing.chiffrer(demande, aujourd_hui)
