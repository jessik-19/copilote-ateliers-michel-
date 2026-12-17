"""Affiche les propriétés réelles des nœuds Devis / FactureFournisseur / Client / Chantier.
Usage (depuis backend/) : python scripts/inspect_graph.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env")); load_dotenv()
except ImportError:
    pass
from app.ia.neo4j_https import Neo4jHTTPS

db = Neo4jHTTPS.from_env()
for label in ("Devis", "FactureFournisseur", "Client", "Chantier"):
    rows = db.run(f"MATCH (n:{label}) RETURN properties(n) AS p LIMIT 10")
    print(f"\n=== {label} ({len(rows)} affichés)")
    for r in rows:
        print({k: v for k, v in r["p"].items()})
print("\n=== relations Devis / Facture")
for r in db.run("MATCH (a)-[r]->(b) WHERE b:Devis OR b:FactureFournisseur "
                "RETURN labels(a)[0] AS de, type(r) AS rel, labels(b)[0] AS vers, count(*) AS n"):
    print(r)
