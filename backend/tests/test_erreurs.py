"""T07, T11, T13 : erreurs 4xx/5xx au format stable, contrôle des entrées, logs, secrets."""
import logging

import pytest

from app.services import activite, referentiel


def erreur(response):
    corps = response.json()
    assert set(corps) == {"error"}, corps
    assert set(corps["error"]) == {"code", "message"}, corps
    return corps["error"]


# ---------- 4xx : la requête est mauvaise ----------

def test_route_inconnue_404(client):
    r = client.get("/route-inconnue")
    assert r.status_code == 404
    assert erreur(r)["code"] == "NOT_FOUND"


def test_mauvaise_methode_405(client):
    r = client.get("/ask")
    assert r.status_code == 405
    assert erreur(r)["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.parametrize("corps", [
    {"question": "x" * 501},               # trop long
    {"question": 42},                       # pas du texte
    {},                                     # champ manquant
])
def test_question_invalide_422(client, corps):
    r = client.post("/ask", json=corps)
    assert r.status_code == 422
    assert erreur(r)["code"] == "INVALID_INPUT"


def test_corps_qui_n_est_pas_du_json_422(client):
    r = client.post("/ask", content="pas du json", headers={"content-type": "application/json"})
    assert r.status_code == 422
    assert erreur(r)["code"] == "INVALID_INPUT"


@pytest.mark.parametrize("ligne", [
    {"ref_produit": "KL-FEN-ALU-01", "quantite": "trois"},
    {"ref_produit": "KL-FEN-ALU-01", "quantite": -1},
    {"ref_produit": "KL-FEN-ALU-01", "quantite": 101},
    {"ref_produit": "", "quantite": 1},
])
def test_ligne_de_devis_invalide_422(client, ligne):
    chantier = {"client": "Test", "age_logement_ans": 20}
    r = client.post("/quotes/preview", json={"chantier": chantier, "lignes": [ligne]})
    assert r.status_code == 422
    assert erreur(r)["code"] == "INVALID_INPUT"


# ---------- 5xx : le serveur a un problème ----------

def test_erreur_interne_500_sans_detail_technique(client, monkeypatch):
    def panne():
        raise RuntimeError("connexion refusée : postgres://user:secret@hote")
    monkeypatch.setattr(activite, "get_kpis", panne)
    r = client.get("/kpis")
    assert r.status_code == 500
    assert erreur(r)["code"] == "INTERNAL_ERROR"
    assert "secret" not in r.text and "postgres" not in r.text


def test_referentiel_indisponible_503(client, monkeypatch):
    def introuvable():
        raise referentiel.ReferentielError("fichier absent")
    monkeypatch.setattr(referentiel, "_charger", introuvable)
    chantier = {"client": "Test", "age_logement_ans": 20}
    r = client.post("/quotes/preview",
                    json={"chantier": chantier, "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 1}]})
    assert r.status_code == 503
    assert erreur(r)["code"] == "REFERENTIEL_UNAVAILABLE"
    assert client.get("/health").json()["referentiel_charge"] is False


# ---------- Logs et sécurité ----------

def test_chaque_requete_est_journalisee(client, caplog):
    with caplog.at_level(logging.INFO, logger="copilote"):
        client.get("/kpis")
        client.get("/route-inconnue")
    lignes = [r.getMessage() for r in caplog.records]
    assert any(l.startswith("GET /kpis 200") for l in lignes)
    assert any(l.startswith("GET /route-inconnue 404") for l in lignes)


def test_controle_de_sante_hors_des_logs_par_defaut(client, caplog):
    with caplog.at_level(logging.INFO, logger="copilote"):
        client.get("/health")
    copilote = [r.getMessage() for r in caplog.records if r.name == "copilote"]
    assert not any("/health" in m for m in copilote)
    with caplog.at_level(logging.DEBUG, logger="copilote"):
        client.get("/health")
    copilote = [r.getMessage() for r in caplog.records if r.name == "copilote"]
    assert any(m.startswith("GET /health 200") for m in copilote)


def test_les_logs_ne_contiennent_pas_le_contenu_des_requetes(client, caplog):
    with caplog.at_level(logging.INFO, logger="copilote"):
        client.post("/ask", json={"question": "question-confidentielle-123"})
    assert "question-confidentielle-123" not in caplog.text


def test_aucun_secret_dans_les_reponses(client, monkeypatch):
    monkeypatch.setenv("NEO4J_PASSWORD", "mot-de-passe-de-test")
    for chemin in ("/health", "/kpis", "/alerts", "/morning-brief", "/openapi.json"):
        assert "mot-de-passe-de-test" not in client.get(chemin).text


def test_cors_autorise_le_front(client):
    r = client.get("/health", headers={"Origin": "https://front.exemple.app"})
    assert "access-control-allow-origin" in r.headers
