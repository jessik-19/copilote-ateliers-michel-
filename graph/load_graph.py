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


def load_cypher_file(filepath: Path) -> None:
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
    finally:
        driver.close()


if __name__ == "__main__":
    cypher_path = Path(__file__).parent / "queries.cypher"
    print(f"Chargement du graphe depuis {cypher_path}...")
    load_cypher_file(cypher_path)
    print("Chargement Neo4j terminé.")
