"""Tests hors ligne du branchement P3 dans app/services/assistant.py."""
import pytest

from app import schemas
from app.services import assistant


def _rep(origine="graphrag"):
    return schemas.AskResponse(trouve=True, reponse="ok", sources=[], origine=origine)


class FauxMoteur:
    def __init__(self):
        self.questions = []

    def repondre(self, question):
        self.questions.append(question)
        return _rep()


def test_par_defaut_comportement_provisoire_de_p4(monkeypatch):
    monkeypatch.delenv("GRAPHRAG_ACTIF", raising=False)
    from app.ia import graphrag

    monkeypatch.setattr(graphrag, "get_engine", lambda: pytest.fail("GraphRAG ne doit pas être appelé"))
    monkeypatch.setattr(assistant, "_repondre_provisoire", lambda q: _rep("provisoire"))
    assert assistant.repondre("accord Millet").origine == "provisoire"


@pytest.mark.parametrize("valeur", ["0", "", "non", "false"])
def test_valeurs_inactives(monkeypatch, valeur):
    monkeypatch.setenv("GRAPHRAG_ACTIF", valeur)
    assert assistant.graphrag_actif() is False


@pytest.mark.parametrize("valeur", ["1", "true", "TRUE", "oui", " on "])
def test_valeurs_actives(monkeypatch, valeur):
    monkeypatch.setenv("GRAPHRAG_ACTIF", valeur)
    assert assistant.graphrag_actif() is True


def test_actif_appelle_graphrag(monkeypatch):
    from app.ia import graphrag

    moteur = FauxMoteur()
    monkeypatch.setenv("GRAPHRAG_ACTIF", "1")
    monkeypatch.setattr(graphrag, "get_engine", lambda: moteur)
    monkeypatch.setattr(assistant, "_repondre_provisoire", lambda q: pytest.fail("provisoire appelé"))
    r = assistant.repondre("Quel est l'accord de Millet ?")
    assert r.origine == "graphrag" and moteur.questions == ["Quel est l'accord de Millet ?"]


@pytest.mark.parametrize("exc", [KeyError("NEO4J_URI"), RuntimeError("x"), OSError("x"), ValueError("x")])
def test_actif_config_absente_reponse_controlee(monkeypatch, exc):
    from app.ia import graphrag

    def boom():
        raise exc

    monkeypatch.setenv("GRAPHRAG_ACTIF", "1")
    monkeypatch.setattr(graphrag, "get_engine", boom)
    r = assistant.repondre("accord Millet")
    assert r.trouve is False and r.origine == "graphrag" and r.reponse == graphrag.INDISPONIBLE


def test_extraire_note_renvoie_fiche_et_preview(monkeypatch):
    from app.ia import extraction

    fiche = {"statut": "a_valider", "client": "M. Rouxel", "age_logement_ans": 20, "usage": "logement",
             "etage": 0, "ascenseur": None, "hyper_centre": None,
             "lignes": [{"ref_produit": "KL-PORTE-ALU-03", "quantite": 1, "depose_totale": None}],
             "informations_manquantes": [], "remarques": None}
    monkeypatch.setattr(extraction, "extract_chantier_note", lambda note: fiche)
    r = assistant.extraire_note("note")
    assert r["fiche"] is fiche and r["preview"]["pret"] is True
    assert r["preview"]["requete"]["lignes"][0]["ref_produit"] == "KL-PORTE-ALU-03"


def test_extraire_note_propage_extraction_error(monkeypatch):
    from app.ia import extraction

    def boom(note):
        raise extraction.ExtractionError("EMPTY_NOTE", "La note est vide.")

    monkeypatch.setattr(extraction, "extract_chantier_note", boom)
    with pytest.raises(extraction.ExtractionError) as e:
        assistant.extraire_note("")
    assert e.value.code == "EMPTY_NOTE"
