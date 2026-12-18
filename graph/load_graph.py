"""Charge le graphe Neo4j Aura à partir de queries.cypher et des fichiers CSV de devis."""
import csv
import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not NEO4J_URI or not NEO4J_PASSWORD:
    raise ValueError("Variables NEO4J_URI et NEO4J_PASSWORD manquantes dans .env")


def load_devis_csv(session) -> None:
    """Charge les devis 2026 et leurs lignes d'ouvrages depuis les CSV vers Neo4j.

    Lit data/clean/devis.csv (95 devis) et data/clean/lignes_devis.csv
    (175 lignes), convertit les champs vides (taux_tva, remarque) en null, puis
    crée les nœuds Devis/OuvrageReleve et les relations COMPORTE_LIGNE avec
    MERGE pour éviter les doublons. Ne renvoie rien.
    """
    base_dir = Path(__file__).parent.parent / "data" / "clean"
    devis_path = base_dir / "devis.csv"
    lignes_path = base_dir / "lignes_devis.csv"

    with open(devis_path, encoding="utf-8") as f:
        devis_rows = list(csv.DictReader(f))

    with open(lignes_path, encoding="utf-8") as f:
        lignes_rows = list(csv.DictReader(f))

    session.run("""
    UNWIND $rows AS row
    MERGE (cl:Client {nom: row.client})
    ON CREATE SET cl.source_fichier = 'devis.csv'
    MERGE (d:Devis {num_devis: row.numero})
    SET d.ville = row.ville,
        d.date_devis = row.date_devis,
        d.montant_ht = toFloat(row.montant_ht),
        d.taux_tva = CASE WHEN row.taux_tva = '' THEN null ELSE toFloat(row.taux_tva) END,
        d.statut = row.statut,
        d.nb_relances = toInteger(row.nb_relances),
        d.remarque = CASE WHEN row.remarque = '' THEN null ELSE row.remarque END,
        d.source_fichier = 'devis.csv'
    MERGE (cl)-[:A_RECU_DEVIS {source_fichier: 'devis.csv'}]->(d)
    """, rows=devis_rows)

    session.run("""
    UNWIND $rows AS row
    MATCH (d:Devis {num_devis: row.numero})
    MERGE (o:OuvrageReleve {nom: row.ouvrage})
    ON CREATE SET o.source_fichier = 'lignes_devis.csv'
    MERGE (d)-[r:COMPORTE_LIGNE {ouvrage: row.ouvrage}]->(o)
    SET r.quantite = toInteger(row.quantite),
        r.source_fichier = 'lignes_devis.csv'
    """, rows=lignes_rows)

    print(f"[CSV] {len(devis_rows)} devis et {len(lignes_rows)} lignes chargés avec succès.")


def load_cypher_file(filepath: Path) -> None:
    """Exécute le script queries.cypher vers l'instance Neo4j Aura.

    Lit les instructions Cypher en ignorant les commentaires, les découpe par
    point-virgule puis les exécute une par une via la session Neo4j active.
    Ne renvoie rien.
    """
    raw_script = filepath.read_text(encoding="utf-8")
    lines = [
        line for line in raw_script.splitlines()
        if not line.strip().startswith("//")
    ]
    statements = [
        stmt.strip()
        for stmt in "\n".join(lines).split(";")
        if stmt.strip()
    ]

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        with driver.session() as session:
            for idx, stmt in enumerate(statements, start=1):
                session.run(stmt)
                print(f"[{idx}/{len(statements)}] Instruction exécutée avec succès.")
            load_devis_csv(session)
    finally:
        driver.close()


if __name__ == "__main__":
    cypher_path = Path(__file__).parent / "queries.cypher"
    print(f"Chargement du graphe depuis {cypher_path}...")
    load_cypher_file(cypher_path)
    print("Chargement Neo4j terminé.")