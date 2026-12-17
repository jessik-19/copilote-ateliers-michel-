"""Charge les CSV propres de data/clean dans PostgreSQL (Supabase ou local).

Usage (depuis la racine du projet) :
    python scripts/clean_data.py     # d'abord, pour produire data/clean
    python scripts/load_sql.py

La connexion vient de la variable DATABASE_URL (fichier .env, jamais committé).
Le script recrée les tables (sql/schema.sql) : il se relance sans risque.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
SCHEMA = ROOT / "sql" / "schema.sql"


def lire_csv(nom: str) -> list[dict]:
    """Lit un CSV de data/clean et remplace les cases vides par None (NULL en base).

    Args:
        nom: nom du fichier dans data/clean, par exemple « devis.csv ».

    Returns:
        Une liste de dictionnaires, une entrée par ligne du CSV.
    """
    with open(CLEAN / nom, encoding="utf-8", newline="") as f:
        # une case vide du CSV devient NULL en base
        return [{k: (v if v != "" else None) for k, v in ligne.items()} for ligne in csv.DictReader(f)]


def charger_env() -> None:
    """Lit le fichier .env à la racine (sans dépendance supplémentaire)."""
    fichier = ROOT / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.strip().startswith("#"):
                cle, valeur = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), valeur.strip())


def main() -> None:
    """Recrée les tables (sql/schema.sql) et y charge les 6 CSV de data/clean.

    La connexion vient de DATABASE_URL (fichier .env). Ordre de chargement :
    clients, référentiel, devis et lignes, poses, écritures comptables.

    Raises:
        SystemExit: si DATABASE_URL est absente.
    """
    charger_env()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL manquante : copiez .env.example en .env et remplissez-la.")

    devis, lignes = lire_csv("devis.csv"), lire_csv("lignes_devis.csv")
    poses, compta = lire_csv("poses.csv"), lire_csv("compta.csv")
    produits, accords = lire_csv("produits.csv"), lire_csv("accords.csv")

    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.execute(SCHEMA.read_text(encoding="utf-8"))

        # 1. Clients : un seul enregistrement par nom, puis on garde leur id
        noms = sorted({d["client"] for d in devis} | {p["client"] for p in poses if p["client"]})
        client_id = {}
        for nom in noms:
            cur.execute("INSERT INTO client (nom) VALUES (%s) RETURNING id", (nom,))
            client_id[nom] = cur.fetchone()[0]

        # 2. Référentiel
        for p in produits:
            cur.execute(
                "INSERT INTO produit (ref, categorie, fournisseur, designation, prix_vente_ht, "
                "temps_pose_h, taux_horaire_ht, uw) VALUES (%(ref)s, %(categorie)s, %(fournisseur)s, "
                "%(designation)s, %(prix_vente_ht)s, %(temps_pose_h)s, %(taux_horaire_ht)s, %(uw)s)", p)
        for a in accords:
            a = {**a, "actif": a["actif"] == "True"}
            cur.execute(
                "INSERT INTO accord_fournisseur (fournisseur, actif, remise_pct, date_fin) "
                "VALUES (%(fournisseur)s, %(actif)s, %(remise_pct)s, %(date_fin)s)", a)

        # 3. Devis puis leurs lignes
        devis_id = {}
        for d in devis:
            cur.execute(
                "INSERT INTO devis (numero, client_id, date_devis, ville, montant_ht, taux_tva, statut, "
                "nb_relances, remarque) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (d["numero"], client_id[d["client"]], d["date_devis"], d["ville"], d["montant_ht"],
                 d["taux_tva"], d["statut"], d["nb_relances"], d["remarque"]))
            devis_id[d["numero"]] = cur.fetchone()[0]
        for l in lignes:
            cur.execute("INSERT INTO ligne_devis (devis_id, ouvrage, quantite) VALUES (%s, %s, %s)",
                        (devis_id[l["numero"]], l["ouvrage"], l["quantite"]))

        # 4. Planning et compta
        for p in poses:
            cur.execute(
                "INSERT INTO pose (semaine, jour, equipe, client_id, adresse, ouvrage, heures_prevues, "
                "heures_reelles, note) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (p["semaine"], p["jour"], p["equipe"], client_id.get(p["client"]), p["adresse"],
                 p["ouvrage"], p["heures_prevues"], p["heures_reelles"], p["note"]))
        for e in compta:
            cur.execute(
                "INSERT INTO ecriture_compta (journal, date_ecriture, compte, libelle_compte, piece, "
                "libelle, debit, credit) VALUES (%(journal)s, %(date_ecriture)s, %(compte)s, "
                "%(libelle_compte)s, %(piece)s, %(libelle)s, %(debit)s, %(credit)s)", e)

    print(f"Chargé : {len(noms)} clients, {len(devis)} devis, {len(lignes)} lignes, {len(poses)} poses, "
          f"{len(compta)} écritures, {len(produits)} produits, {len(accords)} accords.")


if __name__ == "__main__":
    main()
