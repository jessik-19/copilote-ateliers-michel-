from decimal import Decimal

import pytest

from app.pricing import PricingError, calculer_pre_devis, prix_ligne

FENETRE = {"prix_vente_ht": 609.0, "temps_pose_h": 2.5, "taux_horaire_ht": 55.0}   # KL-FEN-ALU-01
BAIE = {"prix_vente_ht": 1470.0, "temps_pose_h": 4.5, "taux_horaire_ht": 55.0}     # KL-BAIE-ALU-02
REF = {"KL-FEN-ALU-01": FENETRE, "KL-BAIE-ALU-02": BAIE}


def test_prix_ligne_fenetre():
    # 609 + 2,5 h x 55 = 746,50
    assert prix_ligne(FENETRE, 1) == Decimal("746.50")


def test_prix_ligne_quantite():
    assert prix_ligne(FENETRE, 3) == Decimal("2239.50")


def test_pre_devis_standard_tva_reduite():  # T06
    devis = calculer_pre_devis(
        [{"ref": "KL-FEN-ALU-01", "quantite": 1}, {"ref": "KL-BAIE-ALU-02", "quantite": 1}], REF, 5.5)
    assert devis["total_ht"] == Decimal("2464.00")      # 746,50 + 1717,50
    assert devis["montant_tva"] == Decimal("135.52")    # 5,5 % arrondi au centime
    assert devis["total_ttc"] == Decimal("2599.52")
    assert devis["statut"] == "brouillon"              # T08 : jamais validé automatiquement


def test_produit_inconnu_aucun_montant():  # T07
    with pytest.raises(PricingError):
        calculer_pre_devis([{"ref": "INCONNU", "quantite": 1}], REF, 10)


@pytest.mark.parametrize("quantite", [0, -2, None, "2"])
def test_quantite_invalide(quantite):
    with pytest.raises(PricingError):
        prix_ligne(FENETRE, quantite)


def test_tva_invalide():
    with pytest.raises(PricingError):
        calculer_pre_devis([{"ref": "KL-FEN-ALU-01", "quantite": 1}], REF, 7)


def test_pre_devis_vide():
    with pytest.raises(PricingError):
        calculer_pre_devis([], REF, 10)
