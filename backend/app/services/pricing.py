"""Calcul du pré-devis. Le prix est TOUJOURS calculé ici, par du code, jamais par le LLM.

Pour chaque ligne :
    fourniture_ht = prix_vente_base_ht x quantite
    heures_pose   = temps_pose x quantite x (1 + somme des majorations du chantier)
    pose_ht       = heures_pose x taux_horaire
    TVA           = taux de la règle RGE/TVA applicable (référentiel), ligne par ligne
Arrondi au centime, au demi supérieur, sur chaque montant de ligne ; les totaux sont des sommes.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app import schemas
from app.services import referentiel

CENT = Decimal("0.01")
CENT_POUR_CENT = Decimal("100")

# Catégorie produit -> (règle RGE, seuil, sens de comparaison)
REGLES_RGE = [
    ("Fenêtres", "RGE-FEN-01", Decimal("1.30"), "max"),
    ("Baies", "RGE-BAIE-02", Decimal("1.40"), "max"),
    ("Portes d'entrée", "RGE-PORTE-03", Decimal("1.40"), "max"),
    ("Volets", "RGE-VOLET-04", Decimal("0.22"), "min_strict"),
]

HYPOTHESES = [
    "Logement de 2 ans ou plus = « achevé depuis plus de 2 ans ».",
    "Le facteur solaire Sw des fenêtres n'est pas dans le référentiel : il est supposé conforme (>= 0,3).",
    "Les majorations de chantier s'additionnent et ne s'appliquent qu'au temps de pose.",
    "La colonne TVA des règles de majoration (MAJ-*) est ignorée : la TVA vient de la règle RGE/TVA du produit.",
    "La remise d'un accord fournisseur porte sur l'achat : elle ne change pas le prix de vente client.",
]


class ProduitInconnu(Exception):
    def __init__(self, ref: str):
        self.ref = ref
        super().__init__(f"Produit inconnu dans le référentiel : {ref}")


def _arrondi(montant: Decimal) -> Decimal:
    return montant.quantize(CENT, rounding=ROUND_HALF_UP)


def _source(regle: referentiel.Regle) -> schemas.Source:
    return schemas.Source(code=regle.code, libelle=regle.libelle, reference=regle.source)


def regle_tva(produit: referentiel.Produit, chantier: schemas.Chantier) -> referentiel.Regle:
    """Choisit LA règle qui fixe la TVA d'un produit sur un chantier."""
    if "Agencement" in produit.categorie:
        return referentiel.get_regle("TVA-NEUF-AGENC-06")
    if chantier.usage != "logement" or chantier.age_logement_ans < 2:
        return referentiel.get_regle("TVA-NEUF-AGENC-06")
    for prefixe, code, seuil, sens in REGLES_RGE:
        if produit.categorie.startswith(prefixe):
            perf = produit.performance
            eligible = perf is not None and (
                perf <= seuil if sens == "max" else perf > seuil)
            if eligible:
                return referentiel.get_regle(code)
            break
    return referentiel.get_regle("TVA-RENO-STD-05")


def regles_majoration(chantier: schemas.Chantier, depose_totale: bool) -> list[referentiel.Regle]:
    regles = []
    if depose_totale:
        regles.append(referentiel.get_regle("MAJ-CHNT-DEPOSE-07"))
    if chantier.etage >= 2 and not chantier.ascenseur:
        regles.append(referentiel.get_regle("MAJ-CHNT-ACCES-08"))
    if chantier.hyper_centre:
        regles.append(referentiel.get_regle("MAJ-CHNT-CENTRE-09"))
    return regles


def avertissement_accord(fournisseur: str, aujourd_hui: date) -> str | None:
    if fournisseur.startswith("Atelier Michel"):
        return None  # fabrication interne, pas d'accord
    accord = referentiel.get_accord(fournisseur)
    if accord is None:
        return f"Aucun accord connu avec {fournisseur} : vérifier le prix d'achat."
    if not accord.actif or (accord.date_fin and accord.date_fin < aujourd_hui):
        return f"Accord {fournisseur} expiré ou inactif : produit hors accord, vérifier le prix."
    return None


def chiffrer(demande: schemas.QuotePreviewRequest, aujourd_hui: date) -> schemas.QuotePreviewResponse:
    lignes, avertissements = [], []
    for demandee in demande.lignes:
        produit = referentiel.get_produit(demandee.ref_produit)
        if produit is None:
            raise ProduitInconnu(demandee.ref_produit)

        tva = regle_tva(produit, demande.chantier)
        majorations = regles_majoration(demande.chantier, demandee.depose_totale)
        maj_pct = sum((r.majoration_pose_pct for r in majorations), Decimal("0"))
        qte = Decimal(demandee.quantite)

        fourniture = _arrondi(produit.prix_vente_ht * qte)
        heures = produit.temps_pose_h * qte * (1 + maj_pct / CENT_POUR_CENT)
        pose = _arrondi(heures * produit.taux_horaire_ht)
        total_ht = fourniture + pose
        montant_tva = _arrondi(total_ht * tva.taux_tva_pct / CENT_POUR_CENT)

        regles = [tva, *majorations]
        lignes.append(schemas.LigneChiffree(
            ref_produit=produit.ref,
            designation=produit.designation,
            fournisseur=produit.fournisseur,
            quantite=demandee.quantite,
            prix_unitaire_ht=produit.prix_vente_ht,
            fourniture_ht=fourniture,
            heures_pose=heures.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            taux_horaire_ht=produit.taux_horaire_ht,
            majoration_pose_pct=maj_pct,
            pose_ht=pose,
            total_ht=total_ht,
            taux_tva_pct=tva.taux_tva_pct,
            montant_tva=montant_tva,
            total_ttc=total_ht + montant_tva,
            sources=[schemas.Source(code=produit.ref, libelle="Tarif produit", reference=produit.source)]
            + [_source(r) for r in regles],
            mentions_obligatoires=[r.mention for r in regles],
        ))
        alerte = avertissement_accord(produit.fournisseur, aujourd_hui)
        if alerte and alerte not in avertissements:
            avertissements.append(alerte)

    total_ht = sum((l.total_ht for l in lignes), Decimal("0"))
    total_tva = sum((l.montant_tva for l in lignes), Decimal("0"))
    return schemas.QuotePreviewResponse(
        client=demande.chantier.client,
        lignes=lignes,
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ht + total_tva,
        avertissements=avertissements,
        hypotheses=HYPOTHESES,
    )
