"""Règles de calcul du pré-devis (pôle Data).

Prix d'une ligne = (prix de vente HT + temps de pose x taux horaire HT) x quantité.
Tous les montants sont en Decimal et arrondis au centime (arrondi commercial).
Un pré-devis sort toujours au statut 'brouillon' : seul Bruno peut le valider.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

TAUX_TVA_AUTORISES = {Decimal("5.5"), Decimal("10"), Decimal("20")}
CENTIME = Decimal("0.01")


class PricingError(ValueError):
    """Donnée manquante ou invalide : on refuse de calculer plutôt que d'inventer un prix."""


def arrondi(montant: Decimal) -> Decimal:
    return montant.quantize(CENTIME, rounding=ROUND_HALF_UP)


def prix_ligne(produit: dict | None, quantite: int) -> Decimal:
    """produit = une ligne du référentiel (prix_vente_ht, temps_pose_h, taux_horaire_ht)."""
    if produit is None:
        raise PricingError("Produit inconnu du référentiel : aucun prix calculé.")
    if not isinstance(quantite, int) or quantite <= 0:
        raise PricingError("La quantité doit être un entier positif.")
    try:
        prix = Decimal(str(produit["prix_vente_ht"]))
        pose = Decimal(str(produit["temps_pose_h"])) * Decimal(str(produit["taux_horaire_ht"]))
    except (KeyError, TypeError, ArithmeticError) as erreur:
        raise PricingError(f"Prix incomplet pour ce produit : {erreur}") from erreur
    return arrondi((prix + pose) * quantite)


def calculer_pre_devis(lignes: list[dict], referentiel: dict[str, dict], taux_tva) -> dict:
    """lignes = [{'ref': 'KL-FEN-ALU-01', 'quantite': 2}, ...] ; referentiel = {ref: produit}."""
    if not lignes:
        raise PricingError("Le pré-devis ne contient aucune ligne.")
    taux = Decimal(str(taux_tva))
    if taux not in TAUX_TVA_AUTORISES:
        raise PricingError("Taux de TVA invalide : 5,5 %, 10 % ou 20 % uniquement.")

    detail = []
    for ligne in lignes:
        montant = prix_ligne(referentiel.get(ligne.get("ref")), ligne.get("quantite"))
        detail.append({"ref": ligne["ref"], "quantite": ligne["quantite"], "montant_ht": montant})

    total_ht = sum((l["montant_ht"] for l in detail), Decimal("0"))
    tva = arrondi(total_ht * taux / 100)
    return {
        "lignes": detail,
        "total_ht": total_ht,
        "taux_tva": taux,
        "montant_tva": tva,
        "total_ttc": total_ht + tva,
        "statut": "brouillon",
    }
