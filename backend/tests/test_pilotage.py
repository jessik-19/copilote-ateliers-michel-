"""T01 (contrat), T09 alertes, T10 brief, T03/T04 questions."""


def test_kpis_contrat(client):
    corps = client.get("/kpis").json()
    for champ in ("devis_en_cours", "montant_en_cours_ht", "taux_transformation_pct",
                  "ca_signe_ht", "origine"):
        assert champ in corps


def test_alertes_accords(client):
    alertes = client.get("/alerts").json()["alertes"]
    assert alertes[0]["type"] == "accord_expire"
    assert alertes[0]["objet"] == "Millet Portes & Fenêtres"
    bientot = {a["objet"] for a in alertes if a["type"] == "accord_expire_bientot"}
    assert {"K-Line", "Deceuninck"} <= bientot  # fin au 31/12, dans 17 jours


def test_brief_coherent_avec_alertes(client):
    brief = client.get("/morning-brief").json()
    nb_alertes = len(client.get("/alerts").json()["alertes"])
    assert brief["resume"].startswith(f"{nb_alertes} alerte(s)")
    assert brief["date"] == "2026-12-14"


def test_question_accords_sourcee(client):
    r = client.post("/ask", json={"question": "Quel fournisseur a un accord actif ?"}).json()
    assert r["trouve"] is True
    assert r["sources"]
    assert "Millet" not in r["reponse"]


def test_question_sans_source_pas_inventee(client):
    r = client.post("/ask", json={"question": "Quel temps fera-t-il demain ?"}).json()
    assert r["trouve"] is False
    assert r["sources"] == []


def test_question_vide_refusee(client):
    r = client.post("/ask", json={"question": ""})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_INPUT"
