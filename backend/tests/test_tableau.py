"""Filtres du tableau de bord, CA par mois, détails des alertes et chantiers du brief.

Valeurs de référence recalculées à la main dans data/clean/devis.csv et poses.csv :
- 2026-T4 : 25 devis ; 8 en attente pour 59 445 € HT ; 9 signés pour 37 466 € HT ;
- 2026-11 : 9 devis ; 28 590 € HT en attente ; 18 086 € HT signés ;
- Mme Pasquier : 11 devis ; 2 en attente pour 12 446 € HT ; 2 signés pour 9 756 € HT ;
- 12 clients ; 11 mois de devis (janvier à novembre 2026) ;
- S49 : 2 poses (mardi Mme Pasquier, vendredi SCI Les Tilleuls).
"""
import pytest

CHAMPS_KPIS = {"devis_en_cours", "montant_en_cours_ht", "taux_transformation_pct",
               "ca_signe_ht", "nb_devis", "periode", "origine"}


# ---------- GET /kpis avec filtres ----------

def test_kpis_sans_filtre_inchanges(client):
    kpis = client.get("/kpis").json()
    assert set(kpis) == CHAMPS_KPIS                     # aucun champ retiré ni renommé
    assert kpis["devis_en_cours"] == 30


def test_kpis_filtre_trimestre(client):
    kpis = client.get("/kpis", params={"periode": "2026-T4"}).json()
    assert set(kpis) == CHAMPS_KPIS
    assert kpis["periode"] == "2026-T4"
    assert kpis["nb_devis"] == 25
    assert kpis["devis_en_cours"] == 8
    assert kpis["montant_en_cours_ht"] == 59445.0
    assert kpis["ca_signe_ht"] == 37466.0


def test_kpis_filtre_mois(client):
    kpis = client.get("/kpis", params={"periode": "2026-11"}).json()
    assert kpis["nb_devis"] == 9
    assert kpis["montant_en_cours_ht"] == 28590.0
    assert kpis["ca_signe_ht"] == 18086.0


def test_kpis_filtre_client_sans_tenir_compte_des_majuscules(client):
    kpis = client.get("/kpis", params={"client": "mme pasquier"}).json()
    assert kpis["nb_devis"] == 11
    assert kpis["devis_en_cours"] == 2
    assert kpis["montant_en_cours_ht"] == 12446.0
    assert kpis["ca_signe_ht"] == 9756.0


def test_kpis_annee_entiere_identiques_a_sans_filtre(client):
    """Même définition du taux avec ou sans filtre, quelle que soit la version d'activite.py."""
    sans = client.get("/kpis").json()
    annee = client.get("/kpis", params={"periode": "2026"}).json()
    for champ in CHAMPS_KPIS - {"periode"}:
        assert annee[champ] == sans[champ], champ


def test_kpis_client_inconnu_renvoie_zero(client):
    kpis = client.get("/kpis", params={"client": "Client qui n'existe pas"}).json()
    assert kpis["nb_devis"] == 0
    assert kpis["taux_transformation_pct"] == 0


@pytest.mark.parametrize("periode", ["2026-T5", "2026-13", "T4", "2026-Q4", "26"])
def test_kpis_periode_invalide_422(client, periode):
    r = client.get("/kpis", params={"periode": periode})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_INPUT"


# ---------- GET /clients ----------

def test_clients_tries_sans_doublon(client):
    noms = client.get("/clients").json()
    assert len(noms) == 12
    assert len(set(noms)) == 12
    assert noms == sorted(noms, key=str.casefold)
    assert "Mme Pasquier" in noms


# ---------- GET /kpis/monthly ----------

def test_ca_par_mois_sans_trou(client):
    mois = client.get("/kpis/monthly").json()
    assert [m["mois"] for m in mois] == [f"2026-{n:02d}" for n in range(1, 12)]
    assert set(mois[0]) == {"mois", "signe_ht", "en_attente_ht"}


def test_ca_par_mois_coherent_avec_les_kpis(client):
    mois = client.get("/kpis/monthly").json()
    kpis = client.get("/kpis").json()
    assert sum(m["signe_ht"] for m in mois) == pytest.approx(kpis["ca_signe_ht"])
    assert sum(m["en_attente_ht"] for m in mois) == pytest.approx(kpis["montant_en_cours_ht"])


def test_ca_par_mois_novembre(client):
    novembre = client.get("/kpis/monthly", params={"periode": "2026-11"}).json()
    assert novembre == [{"mois": "2026-11", "signe_ht": 18086.0, "en_attente_ht": 28590.0}]


def test_ca_par_mois_client_inconnu_liste_vide(client):
    assert client.get("/kpis/monthly", params={"client": "Inconnu"}).json() == []


# ---------- GET /alerts : nouveaux champs ----------

def test_alertes_devis_avec_montant_et_relances(client):
    alertes = client.get("/alerts").json()["alertes"]
    relances = {a["objet"]: a for a in alertes if a["type"] == "devis_sans_reponse"}
    assert relances["D2026-002"]["montant_ht"] == 2910.0
    assert relances["D2026-002"]["nb_relances"] == 1
    assert all(a["montant_ht"] is not None for a in relances.values())


def test_alertes_accords_sans_montant(client):
    alertes = client.get("/alerts").json()["alertes"]
    accords = [a for a in alertes if a["type"] != "devis_sans_reponse"]
    assert all(a["montant_ht"] is None and a["nb_relances"] is None for a in accords)


# ---------- GET /morning-brief : chantiers ----------

def test_brief_chantiers_de_la_semaine(client):
    brief = client.get("/morning-brief", params={"semaine": "S49"}).json()
    assert brief["semaine"] == "S49"
    assert [c["jour"] for c in brief["chantiers"]] == ["mardi", "vendredi"]   # ordre des jours
    mardi = brief["chantiers"][0]
    assert mardi == {"jour": "mardi", "equipe": "Bruno", "client": "Mme Pasquier",
                     "adresse": "Saint-Barthélemy-d'Anjou", "ouvrage": "Baie coulissante alu 240",
                     "heures_prevues": 6.0}
    assert "2 chantiers prévus en S49." in brief["points"]


def test_brief_semaine_en_cours_par_defaut(client):
    brief = client.get("/morning-brief").json()       # date figée au 14/12/2026 : semaine 51
    assert brief["semaine"] == "S51"
    assert brief["chantiers"] == []                   # rien de prévu : liste vide, pas d'erreur
    assert {"date", "resume", "points", "genere_par"} <= set(brief)


@pytest.mark.parametrize("semaine", ["49", "S0", "S54", "semaine49"])
def test_brief_semaine_invalide_422(client, semaine):
    r = client.get("/morning-brief", params={"semaine": semaine})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_INPUT"


def test_planning_absent_503(client, monkeypatch):
    from app.services import chantiers
    monkeypatch.setenv("POSES_PATH", "/chemin/inexistant.csv")
    chantiers._charger_poses.cache_clear()
    try:
        r = client.get("/morning-brief", params={"semaine": "S49"})
        assert r.status_code == 503
        assert r.json()["error"]["code"] == "DATA_UNAVAILABLE"
    finally:
        monkeypatch.delenv("POSES_PATH")
        chantiers._charger_poses.cache_clear()


# ---------- GET /morning-brief : texte en français correct (#81) ----------

def test_brief_nombres_au_format_francais(client):
    points = client.get("/morning-brief").json()["points"]
    assert "30 devis en attente de réponse, pour 210 450,00 € HT." in points
    assert any(p.startswith("Taux de transformation : ") and "." not in p[:-1] and "," in p for p in points)


def test_brief_pluriels_sans_parentheses(client):
    brief = client.get("/morning-brief", params={"semaine": "S49"}).json()
    texte = " ".join([brief["resume"], *brief["points"]])
    assert "(s)" not in texte
    assert brief["resume"].startswith(f"{len(client.get('/alerts').json()['alertes'])} alertes dont 1 critique,")


@pytest.mark.parametrize("valeur, decimales, attendu", [
    (210450, 2, "210 450,00"), (44.8, 1, "44,8"), (81.1, 1, "81,1"), (0, 2, "0,00"), (1234567.891, 2, "1 234 567,89"),
])
def test_format_nombre_francais(valeur, decimales, attendu):
    from app.services.brief import _nombre
    assert _nombre(valeur, decimales) == attendu


@pytest.mark.parametrize("n, attendu", [(0, "0 chantier prévu"), (1, "1 chantier prévu"), (2, "2 chantiers prévus")])
def test_accord_singulier_pluriel(n, attendu):
    from app.services.brief import _accord
    assert _accord(n, "chantier prévu", "chantiers prévus") == attendu
