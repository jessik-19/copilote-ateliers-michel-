"""Alertes visibles dans l'interface (pas de notification externe)."""
from datetime import date, timedelta

from app import schemas
from app.services import activite, referentiel, tableau

DELAI_ACCORD_JOURS = 30
SOURCE_ACCORDS = schemas.Source(
    code="Accords_Fournisseurs", libelle="Accords fournisseurs",
    reference="referentiels-ateliers-michel.xlsx")


def lister(aujourd_hui: date) -> schemas.AlertsResponse:
    alertes: list[schemas.Alert] = []

    for accord in referentiel.get_accords():
        if not accord.actif or (accord.date_fin and accord.date_fin < aujourd_hui):
            alertes.append(schemas.Alert(
                type="accord_expire", niveau="critique", objet=accord.fournisseur,
                echeance=accord.date_fin, source=SOURCE_ACCORDS,
                message=f"Accord {accord.fournisseur} expiré : les produits sont hors accord."))
        elif accord.date_fin and accord.date_fin <= aujourd_hui + timedelta(days=DELAI_ACCORD_JOURS):
            jours = (accord.date_fin - aujourd_hui).days
            alertes.append(schemas.Alert(
                type="accord_expire_bientot", niveau="attention", objet=accord.fournisseur,
                echeance=accord.date_fin, source=SOURCE_ACCORDS,
                message=f"Accord {accord.fournisseur} : fin dans {jours} jours, à renégocier."))

    infos = tableau.get_infos_devis()
    for devis in activite.get_devis_sans_reponse(aujourd_hui):
        info = infos.get(devis["numero"], {})
        alertes.append(schemas.Alert(
            type="devis_sans_reponse", niveau="attention", objet=devis["numero"],
            echeance=devis["date_envoi"],
            source=schemas.Source(code=devis["numero"], libelle="Suivi des devis"),
            message=f"Devis {devis['numero']} ({devis['client']}) sans réponse depuis plus de 10 jours.",
            montant_ht=info.get("montant_ht"), nb_relances=info.get("nb_relances")))

    ordre = {"critique": 0, "attention": 1, "info": 2}
    alertes.sort(key=lambda a: (ordre[a.niveau], a.echeance or date.max))
    return schemas.AlertsResponse(date_reference=aujourd_hui, alertes=alertes)
