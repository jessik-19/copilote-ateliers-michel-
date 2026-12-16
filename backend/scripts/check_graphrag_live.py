"""Vérification manuelle du GraphRAG sur la vraie base Neo4j de P2.

Depuis backend/ :
    python scripts/check_graphrag_live.py                 # Neo4j + questions + Groq
    python scripts/check_graphrag_live.py --no-llm        # Neo4j seul (recherche)
    python scripts/check_graphrag_live.py -q "Question ?" # question libre
    python scripts/check_graphrag_live.py -f questions.txt  # une question par ligne
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    load_dotenv()
except ImportError:
    pass

from app.ia import graphrag as g  # noqa: E402
from app.ia.llm import GroqLLM  # noqa: E402
from app.ia.neo4j_https import Neo4jHTTPS  # noqa: E402

DEFAULT_QUESTIONS = [
    "Quel est l'accord de Millet ?",
    "Quel taux TVA indique RGE-FEN-01 ?",
    "Quelle est la couleur du bureau de Bruno ?",
]


def check_env(need_llm):
    need = ["NEO4J_URI", "NEO4J_PASSWORD"]
    missing = [k for k in need if not os.getenv(k)]
    if need_llm and not (os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")):
        missing.append("GROQ_API_KEY (ou LLM_API_KEY)")
    if missing:
        sys.exit("Variables manquantes : " + ", ".join(missing))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("-q", "--question", action="append")
    ap.add_argument("-f", "--file")
    a = ap.parse_args()
    check_env(not a.no_llm)

    if not a.no_llm:
        l = GroqLLM()
        print(f"0) LLM : base={l.base} modèle={l.model} clé={'oui' if l.key else 'non'}")
    client = Neo4jHTTPS.from_env()
    print("1) Connexion HTTPS :", client.run("RETURN 1 AS n"))

    print("2) Fiches par label :")
    for r in client.run("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY n DESC"):
        print(f"   {r['label']}: {r['n']}")

    rows = client.run(g.CYPHER)
    sans = [r for r in rows if not (r["fichier"] and r["onglet"] and r["ligne"] is not None)]
    print(f"3) Fiches citables : {len(rows)} (sans provenance : {len(sans)})")

    questions = a.question or []
    if a.file:
        questions += [l.strip() for l in Path(a.file).read_text(encoding="utf-8").splitlines() if l.strip()]
    questions = questions or DEFAULT_QUESTIONS

    search = g.Neo4jSearch(client)
    engine = None if a.no_llm else g.get_engine()
    print("4) Questions :")
    for q in questions:
        print(f"\n> {q}")
        if engine is None:
            ps = search.search(q)
            print("  passages :", len(ps) or "aucun (refus attendu)")
            for p in ps:
                print(f"  - {p.code} | {p.reference}")
        else:
            r = engine.repondre(q)
            print(f"  trouve={r.trouve}\n  réponse : {r.reponse}")
            for s in r.sources:
                print(f"  - {s.code} | {s.reference}")


if __name__ == "__main__":
    main()
