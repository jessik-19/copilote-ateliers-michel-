"""Brief du matin, généré à la demande à partir des KPI et des alertes.

Version par règles (déterministe). P3 peut ensuite faire reformuler `points` par le LLM,
sans jamais ajouter de chiffre qui n'est pas dans les données.
"""
from datetime import date

from app import schemas
from app.services import activite, alerts, chantiers


def generer(aujourd_hui: date, semaine: str | None = None) -> schemas.MorningBriefResponse:
    semaine = (semaine or chantiers.semaine_de(aujourd_hui)).upper()
    poses = chantiers.get_chantiers(semaine)
    kpis = activite.get_kpis()
    liste = alerts.lister(aujourd_hui).alertes
    critiques = [a for a in liste if a.niveau == "critique"]

    points = [
        f"{kpis.devis_en_cours} devis en attente de réponse, pour {kpis.montant_en_cours_ht} € HT.",
        f"Taux de transformation : {kpis.taux_transformation_pct} %.",
    ]
    accords = [a for a in liste if a.type != "devis_sans_reponse"]
    relances = [a for a in liste if a.type == "devis_sans_reponse"]
    points += [a.message for a in accords]
    if relances:
        plus_anciens = ", ".join(f"{a.objet} ({a.echeance:%d/%m})" for a in relances[:3])
        points.append(f"{len(relances)} devis sans réponse depuis plus de 10 jours, "
                      f"à relancer en priorité : {plus_anciens}.")

    if poses:
        points.append(f"{len(poses)} chantier(s) prévu(s) en {semaine}.")

    resume = (f"{len(liste)} alerte(s) dont {len(critiques)} critique(s), "
              f"{kpis.devis_en_cours} devis en attente.")
    return schemas.MorningBriefResponse(
        date=aujourd_hui, resume=resume, points=points, genere_par="regles",
        semaine=semaine, chantiers=poses)
