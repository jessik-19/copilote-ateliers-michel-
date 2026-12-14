"""Brief du matin, généré à la demande à partir des KPI et des alertes.

Version par règles (déterministe). P3 peut ensuite faire reformuler `points` par le LLM,
sans jamais ajouter de chiffre qui n'est pas dans les données.
"""
from datetime import date

from app import schemas
from app.services import activite, alerts


def generer(aujourd_hui: date) -> schemas.MorningBriefResponse:
    kpis = activite.get_kpis()
    liste = alerts.lister(aujourd_hui).alertes
    critiques = [a for a in liste if a.niveau == "critique"]

    points = [
        f"{kpis.devis_en_cours} devis en attente de réponse, pour {kpis.montant_en_cours_ht} € HT.",
        f"Taux de transformation : {kpis.taux_transformation_pct} %.",
    ]
    points += [a.message for a in liste]

    resume = (f"{len(liste)} alerte(s) dont {len(critiques)} critique(s), "
              f"{kpis.devis_en_cours} devis en attente.")
    return schemas.MorningBriefResponse(
        date=aujourd_hui, resume=resume, points=points, genere_par="regles")
