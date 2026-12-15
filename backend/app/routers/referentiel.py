"""Questions au référentiel (GraphRAG)."""
from fastapi import APIRouter

from app import schemas
from app.services import assistant

router = APIRouter(tags=["Référentiel"])


@router.post("/ask", response_model=schemas.AskResponse,
             responses={422: {"model": schemas.ErrorResponse}})
def ask(demande: schemas.AskRequest) -> schemas.AskResponse:
    """Répond à une question de Bruno en citant ses sources, ou dit qu'il n'en a pas."""
    return assistant.repondre(demande.question)
