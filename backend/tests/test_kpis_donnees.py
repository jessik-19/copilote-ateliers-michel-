"""T01 et T09 sur les vraies données nettoyées par P1 (data/clean/devis.csv).

Valeurs de référence recalculées à la main dans le CSV :
95 devis ; 30 en attente pour 210 450 € HT ; 30 signés pour 157 238 € HT ; 7 perdus.
Ces tests tournent sans base (DATABASE_URL retirée dans conftest.py) : origine « csv ».
"""
from datetime import date

from app.services import activite


def test_kpis_calcules_sur_les_devis_nettoyes(client):
    kpis = client.get("/kpis").json()
    assert kpis["origine"] == "csv"
    assert kpis["nb_devis"] == 95
    assert kpis["devis_en_cours"] == 30
    assert kpis["montant_en_cours_ht"] == 210450.0
    assert kpis["ca_signe_ht"] == 157238.0
    assert kpis["taux_transformation_pct"] == 44.8   # 30 signés / (30 signés + 7 perdus + 30 en attente)


def test_devis_sans_reponse_depuis_plus_de_10_jours():
    relances = activite.get_devis_sans_reponse(date(2026, 12, 14))
    assert len(relances) == 30
    dates = [r["date_envoi"] for r in relances]
    assert dates == sorted(dates)                      # du plus ancien au plus récent
    assert all(d < date(2026, 12, 4) for d in dates)


def test_un_devis_de_10_jours_tout_juste_n_est_pas_en_alerte():
    plus_recent = max(r["date_envoi"] for r in activite.get_devis_sans_reponse(date(2026, 12, 14)))
    dix_jours_apres = date.fromordinal(plus_recent.toordinal() + 10)
    numeros = [r["date_envoi"] for r in activite.get_devis_sans_reponse(dix_jours_apres)]
    assert plus_recent not in numeros                  # 10 jours pile : pas encore en alerte
    onze_jours_apres = date.fromordinal(plus_recent.toordinal() + 11)
    assert plus_recent in [r["date_envoi"] for r in activite.get_devis_sans_reponse(onze_jours_apres)]


def test_alertes_contiennent_les_devis_a_relancer(client):
    alertes = client.get("/alerts").json()["alertes"]
    relances = [a for a in alertes if a["type"] == "devis_sans_reponse"]
    assert len(relances) == 30
    assert relances[0]["source"]["libelle"] == "Suivi des devis"


def test_brief_resume_les_relances_sans_les_lister_toutes(client):
    points = client.get("/morning-brief").json()["points"]
    lignes_relance = [p for p in points if "sans réponse depuis plus de 10 jours" in p]
    assert len(lignes_relance) == 1
    assert lignes_relance[0].startswith("30 devis")


def test_donnees_absentes_503(client, monkeypatch):
    monkeypatch.setenv("DEVIS_PATH", "/chemin/inexistant.csv")
    activite._charger_devis.cache_clear()
    try:
        r = client.get("/kpis")
        assert r.status_code == 503
        assert r.json()["error"]["code"] == "DATA_UNAVAILABLE"
    finally:
        monkeypatch.delenv("DEVIS_PATH")
        activite._charger_devis.cache_clear()
