"""Contrats JSON de l'API (figés lundi, à ne changer qu'en accord avec le front).

Chaque réponse est un modèle Pydantic : FastAPI le valide et le documente dans /docs.
Une erreur a toujours la même forme : {"error": {"code": "...", "message": "..."}}.
"""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PlainSerializer

# Calculs en Decimal (exacts), mais envoyés au front comme des nombres JSON.
Nombre = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


# ---------- Commun ----------

class ErrorDetail(BaseModel):
    code: str = Field(examples=["UNKNOWN_PRODUCT"])
    message: str = Field(examples=["Produit inconnu dans le référentiel : XX-01"])


class ErrorResponse(BaseModel):
    error: ErrorDetail


class Source(BaseModel):
    """Ce qui justifie une réponse ou un montant. Jamais inventé."""
    code: str = Field(examples=["RGE-FEN-01"])
    libelle: str = Field(examples=["Eligibilité RGE Fenêtres"])
    reference: str | None = Field(default=None, examples=["CGI Art. 278-0 bis A"])


# ---------- GET /health ----------

class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    referentiel_charge: bool


# ---------- GET /kpis ----------

class KpisResponse(BaseModel):
    devis_en_cours: int = Field(description="Devis envoyés sans réponse")
    montant_en_cours_ht: Nombre
    taux_transformation_pct: Nombre = Field(description="Signés / (signés + refusés + envoyés)")
    ca_signe_ht: Nombre
    nb_devis: int
    periode: str = Field(examples=["2026"])
    origine: Literal["mock", "csv", "sql"] = Field(
        description="csv : devis nettoyés par P1 (data/clean) ; sql : base Supabase ; mock : valeurs d'exemple")


class MoisCA(BaseModel):
    """Une barre du graphique « Chiffre d'affaires par mois » (date du devis)."""
    mois: str = Field(examples=["2026-11"])
    signe_ht: Nombre
    en_attente_ht: Nombre


# ---------- POST /ask ----------

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500,
                          examples=["Quel fournisseur a un accord actif ?"])


class AskResponse(BaseModel):
    trouve: bool = Field(description="False = pas de source, donc pas de réponse")
    reponse: str | None
    sources: list[Source]
    origine: Literal["provisoire", "graphrag"]


# ---------- POST /quotes/preview ----------

class Chantier(BaseModel):
    client: str = Field(min_length=1, examples=["M. et Mme Gaudin"])
    age_logement_ans: int = Field(ge=0, le=500, description="Âge du logement en années")
    usage: Literal["logement", "local_professionnel"] = "logement"
    etage: int = Field(default=0, ge=0, le=60)
    ascenseur: bool = False
    hyper_centre: bool = Field(default=False, description="Hyper-centre piéton ou zone ABF")


class LigneDemandee(BaseModel):
    ref_produit: str = Field(min_length=1, examples=["KL-BAIE-ALU-02"])
    quantite: int = Field(gt=0, le=100)
    depose_totale: bool = Field(default=False, description="Dépose de l'ancien dormant scellé")


class QuotePreviewRequest(BaseModel):
    chantier: Chantier
    lignes: list[LigneDemandee] = Field(min_length=1, max_length=50)


class LigneChiffree(BaseModel):
    ref_produit: str
    designation: str
    fournisseur: str
    quantite: int
    prix_unitaire_ht: Nombre
    fourniture_ht: Nombre
    heures_pose: Nombre = Field(description="Heures totales, majorations comprises")
    taux_horaire_ht: Nombre
    majoration_pose_pct: Nombre
    pose_ht: Nombre
    total_ht: Nombre
    taux_tva_pct: Nombre
    montant_tva: Nombre
    total_ttc: Nombre
    sources: list[Source]
    mentions_obligatoires: list[str]


class QuotePreviewResponse(BaseModel):
    statut: Literal["a_valider"] = "a_valider"
    envoi_autorise: Literal[False] = Field(
        default=False, description="Toujours False : seul Bruno valide, dans l'interface")
    client: str
    lignes: list[LigneChiffree]
    total_ht: Nombre
    total_tva: Nombre
    total_ttc: Nombre
    avertissements: list[str]
    hypotheses: list[str]


# ---------- GET /alerts ----------

class Alert(BaseModel):
    type: Literal["accord_expire", "accord_expire_bientot", "devis_sans_reponse"]
    niveau: Literal["info", "attention", "critique"]
    message: str
    objet: str = Field(description="Fournisseur ou numéro de devis concerné")
    echeance: date | None = None
    source: Source
    montant_ht: Nombre | None = Field(default=None, description="Devis sans réponse uniquement")
    nb_relances: int | None = Field(default=None, description="Devis sans réponse uniquement")


class AlertsResponse(BaseModel):
    date_reference: date
    alertes: list[Alert]


# ---------- GET /morning-brief ----------

class Chantier(BaseModel):
    """Une pose prévue dans le planning de Bruno (data/clean/poses.csv)."""
    jour: str = Field(examples=["mardi"])
    equipe: str
    client: str
    adresse: str
    ouvrage: str
    heures_prevues: Nombre | None


class MorningBriefResponse(BaseModel):
    date: date
    resume: str
    points: list[str]
    semaine: str = Field(examples=["S49"], description="Semaine des chantiers listés")
    chantiers: list[Chantier] = Field(default_factory=list, description="Poses prévues cette semaine-là")
    genere_par: Literal["regles", "llm"]


# ---------- POST /notes/extract ----------

class NoteExtractRequest(BaseModel):
    note: str = Field(min_length=1, max_length=5000,
                      examples=["Chez les Gaudin, maison de 1978, 2 fenêtres alu à changer avec dépose."])


class LigneExtraite(BaseModel):
    ref_produit: str | None = Field(description="Référence du catalogue, null si hors catalogue")
    quantite: int | None
    depose_totale: bool | None
    description: str | None = None


class FicheChantier(BaseModel):
    """Ce que l'IA a lu dans la note. null = absent de la note : rien n'est inventé."""
    client: str | None
    age_logement_ans: int | None
    usage: str | None
    etage: int | None
    ascenseur: bool | None
    hyper_centre: bool | None
    ville_chantier: str | None = None
    date_visite: str | None = None
    lignes: list[LigneExtraite]
    informations_manquantes: list[str]
    remarques: str | None = None


class NoteExtractResponse(BaseModel):
    statut: Literal["a_valider"] = "a_valider"
    fiche: FicheChantier
    pret: bool = Field(description="True : `requete` peut être envoyée telle quelle à POST /quotes/preview")
    requete: QuotePreviewRequest | None
    bloquants: list[str] = Field(description="Ce qu'il faut compléter avant de chiffrer")
    a_confirmer: list[str] = Field(description="Valeurs par défaut retenues, à faire confirmer par Bruno")
    lignes_exclues: list[str]
