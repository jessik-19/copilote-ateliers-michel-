"""POST /notes/extract : note de chantier -> fiche structurée (module 1 du kit).

L'IA est remplacée par une fausse extraction : ces tests vérifient la route (contrat, erreurs,
activation), pas le LLM. Les tests de l'extraction elle-même sont ceux de P3 (test_p3_extraction.py).
"""
import pytest

from app.ia.extraction import ExtractionError
from app.services import assistant

NOTE = "Chez les Gaudin, maison de 1978, 2 fenêtres alu KL à changer avec dépose, rez-de-chaussée."

FICHE = {
    "statut": "a_valider", "client": "M. et Mme Gaudin", "age_logement_ans": 48, "usage": "logement",
    "etage": 0, "ascenseur": None, "hyper_centre": None, "ville_chantier": None, "date_visite": None,
    "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 2, "depose_totale": True}],
    "informations_manquantes": ["ascenseur : oui ou non"], "remarques": None,
}
PREVIEW = {
    "pret": True,
    "requete": {"chantier": {"client": "M. et Mme Gaudin", "age_logement_ans": 48, "usage": "logement",
                             "etage": 0, "ascenseur": False, "hyper_centre": False},
                "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 2, "depose_totale": True}]},
    "bloquants": [], "a_confirmer": ["ascenseur non précisé (non retenu)"], "lignes_exclues": [],
}


@pytest.fixture
def actif(monkeypatch):
    monkeypatch.setenv("GRAPHRAG_ACTIF", "1")


def test_note_transformee_en_fiche_puis_chiffrable(client, actif, monkeypatch):
    recu = {}

    def fausse_extraction(note):
        recu["note"] = note
        return {"fiche": FICHE, "preview": PREVIEW}
    monkeypatch.setattr(assistant, "extraire_note", fausse_extraction)

    r = client.post("/notes/extract", json={"note": NOTE})
    assert r.status_code == 200
    corps = r.json()
    assert recu["note"] == NOTE
    assert corps["statut"] == "a_valider"
    assert corps["fiche"]["client"] == "M. et Mme Gaudin"
    assert corps["pret"] is True
    assert corps["a_confirmer"] == ["ascenseur non précisé (non retenu)"]

    # La requête renvoyée se chiffre telle quelle : le prix vient du code, jamais du LLM.
    devis = client.post("/quotes/preview", json=corps["requete"])
    assert devis.status_code == 200
    assert devis.json()["envoi_autorise"] is False


def test_note_incomplete_pas_de_requete(client, actif, monkeypatch):
    fiche = {**FICHE, "client": None, "age_logement_ans": None}
    preview = {**PREVIEW, "pret": False, "requete": None,
               "bloquants": ["nom du client", "âge du logement"]}
    monkeypatch.setattr(assistant, "extraire_note", lambda note: {"fiche": fiche, "preview": preview})
    corps = client.post("/notes/extract", json={"note": NOTE}).json()
    assert corps["pret"] is False
    assert corps["requete"] is None
    assert corps["bloquants"] == ["nom du client", "âge du logement"]


def test_desactivee_sans_graphrag_actif(client, monkeypatch):
    monkeypatch.delenv("GRAPHRAG_ACTIF", raising=False)
    monkeypatch.setattr(assistant, "extraire_note", lambda note: pytest.fail("ne doit pas appeler l'IA"))
    r = client.post("/notes/extract", json={"note": NOTE})
    assert r.status_code == 503
    assert r.json() == {"error": {"code": "EXTRACTION_DISABLED",
                                  "message": "La lecture des notes n'est pas activée sur ce serveur."}}


@pytest.mark.parametrize("corps", [{}, {"note": ""}, {"note": "x" * 5001}, {"note": 12}])
def test_note_invalide_422(client, actif, corps):
    r = client.post("/notes/extract", json=corps)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_INPUT"


@pytest.mark.parametrize("code, statut", [
    ("LLM_UNAVAILABLE", 503), ("GRAPH_UNAVAILABLE", 503), ("CATALOG_EMPTY", 503),
    ("INVALID_LLM_OUTPUT", 502), ("EMPTY_NOTE", 422),
])
def test_erreurs_de_l_ia_au_format_commun(client, actif, monkeypatch, code, statut):
    def panne(note):
        raise ExtractionError(code, "Message lisible pour Bruno.")
    monkeypatch.setattr(assistant, "extraire_note", panne)
    r = client.post("/notes/extract", json={"note": NOTE})
    assert r.status_code == statut
    assert r.json() == {"error": {"code": code, "message": "Message lisible pour Bruno."}}
