"""Brief du matin, généré à la demande à partir des KPI et des alertes.

Version par règles (déterministe). P3 peut ensuite faire reformuler `points` par le LLM,
sans jamais ajouter de chiffre qui n'est pas dans les données.
"""
from datetime import date

from app import schemas
from app.services import activite, alerts, chantiers


def _nombre(valeur, decimales: int) -> str:
    """Nombre au format français : 210 450,00 ou 44,8."""
    texte = f"{float(valeur):,.{decimales}f}"            # 210,450.00
    return texte.replace(",", " ").replace(".", ",")      # 210 450,00


def _accord(n: int, singulier: str, pluriel: str) -> str:
    """« 1 alerte », « 0 alerte », « 35 alertes » (en français, 0 et 1 sont au singulier)."""
    return f"{n} {singulier if n <= 1 else pluriel}"


def generer(aujourd_hui: date, semaine: str | None = None) -> schemas.MorningBriefResponse:
    semaine = (semaine or chantiers.semaine_de(aujourd_hui)).upper()
    poses = chantiers.get_chantiers(semaine)
    kpis = activite.get_kpis()
    liste = alerts.lister(aujourd_hui).alertes
    critiques = [a for a in liste if a.niveau == "critique"]

    points = [
        f"{kpis.devis_en_cours} devis en attente de réponse, pour {_nombre(kpis.montant_en_cours_ht, 2)} € HT.",
        f"Taux de transformation : {_nombre(kpis.taux_transformation_pct, 1)} %.",
    ]
    accords = [a for a in liste if a.type != "devis_sans_reponse"]
    relances = [a for a in liste if a.type == "devis_sans_reponse"]
    points += [a.message for a in accords]
    if relances:
        plus_anciens = ", ".join(f"{a.objet} ({a.echeance:%d/%m})" for a in relances[:3])
        points.append(f"{len(relances)} devis sans réponse depuis plus de 10 jours, "
                      f"à relancer en priorité : {plus_anciens}.")

    if poses:
        points.append(f"{_accord(len(poses), 'chantier prévu', 'chantiers prévus')} en {semaine}.")

    resume = (f"{_accord(len(liste), 'alerte', 'alertes')} dont "
              f"{_accord(len(critiques), 'critique', 'critiques')}, "
              f"{kpis.devis_en_cours} devis en attente.")
    return schemas.MorningBriefResponse(
        date=aujourd_hui, resume=resume, points=points, genere_par="regles",
        semaine=semaine, chantiers=poses)
