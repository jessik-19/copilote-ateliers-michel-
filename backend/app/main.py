"""API du copilote des Ateliers Michel.

Contrats figés : GET /health, GET /kpis, POST /ask, POST /quotes/preview,
GET /alerts, GET /morning-brief. Documentation interactive sur /docs.
"""
import logging
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import schemas
from app.routers import devis, pilotage, referentiel as referentiel_router
from app.services import activite, referentiel
from app.services.pricing import ProduitInconnu

VERSION = "0.2.0"
logger = logging.getLogger("copilote")

app = FastAPI(
    title="Copilote Ateliers Michel",
    description="API du copilote d'atelier de Bruno (données fictives). "
                "Toute erreur a la forme {\"error\": {\"code\", \"message\"}}.",
    version=VERSION,
)

# En production, ALLOWED_ORIGINS = l'URL Vercel du front (plusieurs : séparées par des virgules).
origines = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origines,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ---------- Erreurs : toujours le même format ----------

def erreur(status: int, code: str, message: str) -> JSONResponse:
    corps = schemas.ErrorResponse(error=schemas.ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status, content=corps.model_dump())


@app.exception_handler(RequestValidationError)
async def entree_invalide(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = "; ".join(
        f"{'.'.join(str(p) for p in e['loc'] if p != 'body')} : {e['msg']}" for e in exc.errors())
    return erreur(422, "INVALID_INPUT", details)


@app.exception_handler(ProduitInconnu)
async def produit_inconnu(_: Request, exc: ProduitInconnu) -> JSONResponse:
    return erreur(422, "UNKNOWN_PRODUCT", str(exc))


@app.exception_handler(referentiel.ReferentielError)
async def referentiel_indisponible(_: Request, exc: referentiel.ReferentielError) -> JSONResponse:
    logger.error("Référentiel indisponible : %s", exc)
    return erreur(503, "REFERENTIEL_UNAVAILABLE", "Le référentiel est momentanément indisponible.")


@app.exception_handler(activite.DonneesIndisponibles)
async def donnees_indisponibles(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Données d'activité indisponibles : %s", exc)
    return erreur(503, "DATA_UNAVAILABLE", "Les données des devis sont momentanément indisponibles.")


@app.exception_handler(StarletteHTTPException)
async def http_erreur(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return erreur(exc.status_code, codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


@app.exception_handler(Exception)
async def erreur_interne(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Erreur non prévue")
    return erreur(500, "INTERNAL_ERROR", "Erreur interne. Réessayez ou contactez l'équipe.")


# ---------- Routes ----------

@app.get("/health", response_model=schemas.HealthResponse, tags=["Système"])
def health() -> schemas.HealthResponse:
    """Vérifie que l'API est en ligne et que le référentiel se charge."""
    return schemas.HealthResponse(
        status="ok", version=VERSION, referentiel_charge=referentiel.est_disponible())


app.include_router(pilotage.router)
app.include_router(referentiel_router.router)
app.include_router(devis.router)
