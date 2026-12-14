"""T06, T07, T08 : calcul du pré-devis, entrées incomplètes, validation humaine."""
import pytest

GAUDIN = {"client": "M. et Mme Gaudin", "age_logement_ans": 48}


def preview(client, chantier, lignes):
    return client.post("/quotes/preview", json={"chantier": chantier, "lignes": lignes})


def test_baie_rge_avec_depose_totale(client):
    # 1 470,00 + 4,5 h x 1,25 x 55 = 309,375 -> 309,38 ; TVA 5,5 % de 1 779,38 = 97,87
    r = preview(client, GAUDIN, [{"ref_produit": "KL-BAIE-ALU-02", "quantite": 1, "depose_totale": True}])
    assert r.status_code == 200
    devis = r.json()
    ligne = devis["lignes"][0]
    assert ligne["fourniture_ht"] == 1470.00
    assert ligne["pose_ht"] == 309.38
    assert ligne["taux_tva_pct"] == 5.5
    assert devis["total_ht"] == 1779.38
    assert devis["total_tva"] == 97.87
    assert devis["total_ttc"] == 1877.25
    codes = [s["code"] for s in ligne["sources"]]
    assert "RGE-BAIE-02" in codes and "MAJ-CHNT-DEPOSE-07" in codes


def test_volet_delta_r_au_seuil_pas_eligible(client):
    # Delta R = 0,22 n'est pas > 0,22 : TVA 10 % (TVA-RENO-STD-05), pas 5,5 %
    r = preview(client, {"client": "Test", "age_logement_ans": 10},
                [{"ref_produit": "VR-SOLAIRE-BUB-08", "quantite": 2}])
    ligne = r.json()["lignes"][0]
    assert ligne["taux_tva_pct"] == 10.0
    assert ligne["total_ht"] == 1044.00 + 165.00
    assert ligne["montant_tva"] == 120.90


def test_logement_neuf_tva_20(client):
    r = preview(client, {"client": "Test", "age_logement_ans": 1},
                [{"ref_produit": "KL-FEN-ALU-01", "quantite": 1}])
    assert r.json()["lignes"][0]["taux_tva_pct"] == 20.0


def test_majorations_acces_et_centre_s_additionnent(client):
    chantier = {"client": "Copro", "age_logement_ans": 30, "etage": 3, "ascenseur": False,
                "hyper_centre": True}
    r = preview(client, chantier, [{"ref_produit": "PVC-FEN-CONF-04", "quantite": 1}])
    ligne = r.json()["lignes"][0]
    assert ligne["majoration_pose_pct"] == 25.0
    assert ligne["heures_pose"] == 2.5  # 2,0 h x 1,25


def test_fournisseur_hors_accord_averti(client):
    r = preview(client, GAUDIN, [{"ref_produit": "BOIS-FEN-MELEZE-13", "quantite": 1}])
    assert any("Millet" in a for a in r.json()["avertissements"])


def test_jamais_envoye_automatiquement(client):
    devis = preview(client, GAUDIN, [{"ref_produit": "KL-FEN-ALU-01", "quantite": 1}]).json()
    assert devis["statut"] == "a_valider"
    assert devis["envoi_autorise"] is False


def test_produit_inconnu_pas_de_montant(client):
    r = preview(client, GAUDIN, [{"ref_produit": "XX-INVENTE", "quantite": 1}])
    assert r.status_code == 422
    assert r.json() == {"error": {"code": "UNKNOWN_PRODUCT",
                                  "message": "Produit inconnu dans le référentiel : XX-INVENTE"}}


@pytest.mark.parametrize("corps", [
    {"chantier": GAUDIN, "lignes": []},
    {"chantier": GAUDIN, "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 0}]},
    {"chantier": {"client": "Sans age"}, "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 1}]},
    {"lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 1}]},
])
def test_entree_incomplete_refusee(client, corps):
    r = client.post("/quotes/preview", json=corps)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_INPUT"
    assert "total_ht" not in r.text
