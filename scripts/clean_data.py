"""Nettoyage des données brutes de Bruno (data/raw) vers des CSV propres (data/clean).

Usage (depuis la racine du projet) :
    python scripts/clean_data.py

Le script se relance sans risque : il réécrit les fichiers de data/clean à chaque fois.
"""
from __future__ import annotations

import csv
import re
from datetime import date, datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
ANNEE = 2026  # année des devis quand Bruno ne l'a pas écrite


# ---------------------------------------------------------------------------
# Fonctions de normalisation (une valeur en entrée, une valeur propre en sortie)
# ---------------------------------------------------------------------------

def normalize_numero(valeur) -> str | None:
    """'D2026-001', 'D2', '2026/7' -> 'D2026-001', 'D2026-002', 'D2026-007'."""
    if valeur is None:
        return None
    texte = str(valeur).strip()
    chiffres = re.findall(r"\d+", texte)
    if not chiffres:
        return None
    numero = int(chiffres[-1])  # le dernier nombre est le numéro du devis
    return f"D{ANNEE}-{numero:03d}"


def normalize_date(valeur) -> date | None:
    """Accepte une vraie date Excel, '11/10', '17-10-26' ou '17/02/2026'."""
    if valeur is None:
        return None
    if isinstance(valeur, datetime):
        return valeur.date()
    if isinstance(valeur, date):
        return valeur
    morceaux = re.split(r"[/\-.]", str(valeur).strip())
    try:
        jour, mois = int(morceaux[0]), int(morceaux[1])
        if len(morceaux) == 2:
            annee = ANNEE
        else:
            annee = int(morceaux[2])
            if annee < 100:
                annee += 2000
        return date(annee, mois, jour)
    except (ValueError, IndexError):
        return None


def normalize_amount(valeur) -> float | None:
    """7920, '2910', '8 330€', '8600 €', '1 470,00 €' -> nombre (float)."""
    if valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        return float(valeur)
    texte = str(valeur)
    texte = texte.replace("€", "").replace(" ", "").replace(" ", "").replace(" ", "")
    texte = texte.replace(",", ".")
    try:
        return float(texte)
    except ValueError:
        return None


def normalize_tva(valeur) -> float | None:
    """'5,5 RGE', '5.5%', '10%', '20' -> 5.5 / 10.0 / 20.0 ; '?' ou vide -> None (à vérifier)."""
    if valeur is None:
        return None
    texte = str(valeur).replace(",", ".")
    if "5.5" in texte:
        return 5.5
    if re.search(r"\b10\b", texte):
        return 10.0
    if re.search(r"\b20\b", texte):
        return 20.0
    return None


STATUTS = {
    "signe": "signé", "signé": "signé", "ok": "signé",
    "envoyé": "en attente", "envoye": "en attente", "en attente": "en attente",
    "perdu": "perdu",
    "à refaire": "à refaire", "a refaire": "à refaire",
}


def normalize_status(valeur) -> str:
    """'SIGNE', 'ok', 'relancé 2x', 'en attente', vide... -> signé / en attente / perdu / à refaire / inconnu."""
    if valeur is None or str(valeur).strip() == "":
        return "inconnu"
    texte = str(valeur).strip().lower()
    if texte.startswith("relanc"):
        return "en attente"
    return STATUTS.get(texte, "inconnu")


def normalize_relances(valeur) -> int:
    """'2' -> 2 ; 'oui' ou 'x' -> 1 ; vide -> 0."""
    if valeur is None:
        return 0
    texte = str(valeur).strip().lower()
    if texte.isdigit():
        return int(texte)
    return 1 if texte in {"oui", "x"} else 0


def normalize_client(valeur) -> str | None:
    """'MME PASQUIER' -> 'Mme Pasquier', 'M. DROUET' -> 'M. Drouet' ; les noms déjà propres restent identiques."""
    if valeur is None:
        return None
    texte = str(valeur).strip()
    if not texte.isupper():
        return texte  # déjà écrit proprement (ex. 'SCI Les Tilleuls' garde son sigle)
    mots = ["-".join(partie.capitalize() for partie in mot.split("-")) for mot in texte.split()]
    return " ".join(mots)


JOURS = {"lun": "lundi", "mar": "mardi", "mer": "mercredi", "jeu": "jeudi", "ven": "vendredi", "sam": "samedi"}


def normalize_jour(valeur) -> str | None:
    """'lun', 'Lundi', 'mar' -> 'lundi', 'mardi'..."""
    if valeur is None:
        return None
    return JOURS.get(str(valeur).strip().lower()[:3])


def parse_nombre_fr(valeur) -> float | None:
    """'420,00 €', '2,5 h', '1,30' -> 420.0, 2.5, 1.3."""
    if valeur is None:
        return None
    texte = re.sub(r"[^\d,.\-]", "", str(valeur)).replace(",", ".")
    try:
        return float(texte)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Nettoyage fichier par fichier
# ---------------------------------------------------------------------------

def clean_devis(chemin: Path) -> tuple[list[dict], list[dict]]:
    """Retourne (devis, lignes_devis) sans lignes vides ni doublons de numéro."""
    feuille = openpyxl.load_workbook(chemin, data_only=True)["suivi devis 2026 (vrai)"]
    devis, lignes, deja_vus = [], [], set()
    for ligne in feuille.iter_rows(min_row=3, values_only=True):
        if not any(ligne):
            continue  # ligne vide
        numero = normalize_numero(ligne[0])
        if numero is None or numero in deja_vus:
            continue  # doublon : on garde la première occurrence
        deja_vus.add(numero)
        devis.append({
            "numero": numero,
            "client": normalize_client(ligne[2]),
            "ville": ligne[3],
            "date_devis": normalize_date(ligne[1]),
            "montant_ht": normalize_amount(ligne[5]),
            "taux_tva": normalize_tva(ligne[6]),
            "statut": normalize_status(ligne[7]),
            "nb_relances": normalize_relances(ligne[8]),
            "remarque": ligne[9],
        })
        for ouvrage in str(ligne[4] or "").split(","):
            if ouvrage.strip():
                lignes.append({"numero": numero, "ouvrage": ouvrage.strip(), "quantite": 1})
    return devis, lignes


def clean_planning(chemin: Path) -> list[dict]:
    """Nettoie le planning des poses 2026 (Excel de Bruno).

    Args:
        chemin: chemin du fichier « planning poses 2026.xlsx ».

    Returns:
        Une liste de poses (une par ligne non vide) : semaine, jour, équipe,
        client, adresse, ouvrage, heures prévues, heures réelles et note.
    """
    feuille = openpyxl.load_workbook(chemin, data_only=True).active
    poses = []
    for ligne in feuille.iter_rows(min_row=3, values_only=True):
        if not any(ligne):
            continue
        poses.append({
            "semaine": ligne[0],
            "jour": normalize_jour(ligne[1]),
            "equipe": ligne[2],
            "client": normalize_client(ligne[3]),
            "adresse": ligne[4],
            "ouvrage": ligne[5],
            "heures_prevues": normalize_amount(ligne[6]),
            "heures_reelles": normalize_amount(ligne[7]),
            "note": ligne[8],
        })
    return poses


def clean_compta(chemin: Path) -> list[dict]:
    """Export du cabinet : latin-1, séparateur ';', décimales à virgule, dates AAAAMMJJ."""
    with open(chemin, encoding="latin-1", newline="") as f:
        lignes_utiles = [l for l in f if not l.startswith("#")]
    ecritures = []
    for ligne in csv.DictReader(lignes_utiles, delimiter=";"):
        ecritures.append({
            "journal": ligne["JournalCode"],
            "date_ecriture": datetime.strptime(ligne["EcritureDate"], "%Y%m%d").date(),
            "compte": ligne["CompteNum"],
            "libelle_compte": ligne["CompteLib"],
            "piece": ligne["PieceRef"],
            "libelle": ligne["EcritureLib"],
            "debit": normalize_amount(ligne["Debit"]) or 0.0,
            "credit": normalize_amount(ligne["Credit"]) or 0.0,
        })
    return ecritures


def clean_referentiel(chemin: Path) -> tuple[list[dict], list[dict]]:
    """Lit le référentiel Excel : produits du catalogue et accords fournisseurs.

    Les prix et les temps sont écrits en texte (« 1 470,00 € ») : ils sont
    convertis en nombres. Un accord est actif si la colonne vaut « oui ».

    Args:
        chemin: chemin du fichier « referentiels-ateliers-michel.xlsx ».

    Returns:
        Un couple (produits, accords) de listes de dictionnaires.
    """
    classeur = openpyxl.load_workbook(chemin, data_only=True)
    produits = []
    for l in classeur["Grille_Tarifs_Fournisseurs"].iter_rows(min_row=2, values_only=True):
        if not l[0]:
            continue
        produits.append({
            "ref": l[0], "categorie": l[1], "fournisseur": l[2], "designation": l[3],
            "prix_vente_ht": parse_nombre_fr(l[7]),
            "temps_pose_h": parse_nombre_fr(l[8]),
            "taux_horaire_ht": parse_nombre_fr(l[9]),
            "uw": parse_nombre_fr(l[10]),
        })
    accords = []
    for l in classeur["Accords_Fournisseurs"].iter_rows(min_row=2, values_only=True):
        if not l[0]:
            continue
        accords.append({
            "fournisseur": l[0],
            "actif": str(l[1]).strip().lower() == "oui",
            "remise_pct": parse_nombre_fr(l[2]) or 0.0,
            "date_fin": normalize_date(datetime.strptime(str(l[3])[:10], "%Y-%m-%d")) if l[3] else None,
        })
    return produits, accords


def ecrire_csv(chemin: Path, lignes: list[dict]) -> None:
    """Écrit une liste de dictionnaires dans un CSV UTF-8 avec en-tête.

    Args:
        chemin: fichier CSV à créer (écrasé s'il existe).
        lignes: lignes à écrire ; les clés de la première ligne donnent les colonnes.
    """
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        writer.writeheader()
        writer.writerows(lignes)


def main() -> None:
    """Nettoie tout le dossier data/raw et écrit les 6 CSV de data/clean.

    Sources -> CSV : suivi des devis -> devis.csv et lignes_devis.csv ;
    planning -> poses.csv ; export comptable -> compta.csv ;
    référentiel -> produits.csv et accords.csv. Affiche le nombre de lignes.
    """
    CLEAN.mkdir(parents=True, exist_ok=True)
    devis, lignes = clean_devis(RAW / "01-Tableurs-de-Bruno" / "SUIVI DEVIS 2026 v3 FINAL (2).xlsx")
    poses = clean_planning(RAW / "01-Tableurs-de-Bruno" / "planning poses 2026.xlsx")
    compta = clean_compta(RAW / "02-Comptabilite" / "export_compta_2026_cabinet.csv")
    produits, accords = clean_referentiel(RAW / "referentiels-ateliers-michel.xlsx")

    ecrire_csv(CLEAN / "devis.csv", devis)
    ecrire_csv(CLEAN / "lignes_devis.csv", lignes)
    ecrire_csv(CLEAN / "poses.csv", poses)
    ecrire_csv(CLEAN / "compta.csv", compta)
    ecrire_csv(CLEAN / "produits.csv", produits)
    ecrire_csv(CLEAN / "accords.csv", accords)

    print(f"devis : {len(devis)} | lignes : {len(lignes)} | poses : {len(poses)} | "
          f"écritures compta : {len(compta)} | produits : {len(produits)} | accords : {len(accords)}")


if __name__ == "__main__":
    main()
