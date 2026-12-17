"""Banc d'essai P3 : les 10 questions de Bruno (GraphRAG) et l'extraction des notes (graphe P2).

Depuis backend/ (PowerShell). Utilise le même chemin que l'API : app.services.assistant.

  Questions (GraphRAG, GRAPHRAG_ACTIF forcé à 1 pour ce script) :
    python scripts/run_p3.py questions "Quel est l'accord de Millet ?"
    python scripts/run_p3.py questions --fichier questions.txt --out ../docs/questions-test.md
    python scripts/run_p3.py questions --interactif

  Notes de chantier et mémos (extraction P3-02, catalogue et clients lus dans Neo4j) :
    python scripts/run_p3.py notes                              # les 4 notes du projet
    python scripts/run_p3.py notes --fichier "C:\\chemin\\memo.txt"
    python scripts/run_p3.py notes --interactif
    (toutes les options de scripts/check_extraction_live.py sont acceptées)

Fichier de questions : une question par ligne, optionnellement suivie de « || réponse attendue » ;
les lignes vides et celles qui commencent par # sont ignorées.
"""
import argparse
import re
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    load_dotenv()
except ImportError:
    pass


def lire_questions(chemin):
    data = Path(str(chemin).strip().strip('"')).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            texte = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        texte = data.decode("latin-1")
    questions = []
    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.startswith("|"):  # ligne d'un tableau markdown : | n | question | attendu | source | ...
            cases = [c.strip() for c in re.split(r"(?<!\\)\|", ligne.strip("|"))]
            if len(cases) < 2 or not cases[0].isdigit():
                continue  # en-tête et séparateur ignorés
            attendu = cases[2].replace("\\|", "|") if len(cases) > 2 else ""
            source = cases[3].replace("\\|", "|") if len(cases) > 3 else ""
            if attendu and source:
                attendu += f" [source attendue : {source}]"
            questions.append((cases[1].replace("\\|", "|"), attendu))
            continue
        question, _, attendu = ligne.partition("||")
        questions.append((question.strip(), attendu.strip()))
    return questions


def poser(question, assistant):
    """Pose une question via assistant.repondre. Renvoie (réponse, trouve, sources[str])."""
    r = assistant.repondre(question)
    sources = [" | ".join(x for x in (s.code, s.libelle, s.reference) if x) for s in r.sources]
    return (r.reponse or ""), bool(r.trouve), sources


def afficher(i, question, attendu, reponse, trouve, sources):
    print(f"\n[{i}] {question}")
    print(f"  trouve={trouve}")
    print(f"  réponse : {reponse}")
    for s in sources:
        print(f"  - {s}")
    if attendu:
        print(f"  attendu : {attendu}")


def _cellule(texte):
    return str(texte).replace("|", "\\|").replace("\r", " ").replace("\n", "<br>")


def ecrire_markdown(chemin, lignes):
    out = ["# Les 10 questions de Bruno : réponses du copilote (GraphRAG)", "",
           "Verdict à remplir à la main avec P1 et P2 : correct / partiel / faux ; source juste ou non. "
           "Un refus est le bon résultat sur une question hors référentiel.", "",
           "| # | Question | Attendu | Réponse du copilote | Trouvé | Sources | Verdict |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, (q, att, rep, trouve, sources) in enumerate(lignes, 1):
        out.append("| " + " | ".join([
            str(i), _cellule(q), _cellule(att or "à compléter"), _cellule(rep),
            "oui" if trouve else "non", _cellule("<br>".join(sources) or "aucune"), ""]) + " |")
    out += ["", "## Comparaison avec un LLM qui reçoit le tableur dans son prompt", "", "À compléter.", ""]
    p = Path(str(chemin).strip().strip('"'))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(out), encoding="utf-8")


def cmd_questions(argv):
    ap = argparse.ArgumentParser(prog="run_p3.py questions")
    ap.add_argument("question", nargs="*", help="une ou plusieurs questions entre guillemets")
    ap.add_argument("--fichier", help="fichier de questions (une par ligne, « || attendu » facultatif)")
    ap.add_argument("--interactif", action="store_true", help="saisir les questions une à une")
    ap.add_argument("--pause", type=float, default=0, help="secondes entre deux questions (limite Groq)")
    ap.add_argument("--debug", action="store_true", help="affiche les passages envoyés au LLM")
    ap.add_argument("--out", help="écrit un tableau Markdown (par exemple ../docs/questions-test.md)")
    a = ap.parse_args(argv)

    manquantes = [k for k in ("NEO4J_URI", "NEO4J_PASSWORD") if not os.getenv(k)]
    if not (os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")):
        manquantes.append("GROQ_API_KEY (ou LLM_API_KEY)")
    if manquantes:
        sys.exit("Variables manquantes : " + ", ".join(manquantes))

    questions = [(q, "") for q in a.question]
    if a.fichier:
        try:
            questions += lire_questions(a.fichier)
        except OSError:
            sys.exit(f"Fichier introuvable : {a.fichier}")
    if not questions and not a.interactif:
        sys.exit("Donnez une question, --fichier questions.txt ou --interactif.")

    os.environ["GRAPHRAG_ACTIF"] = "1"
    from app.services import assistant

    lignes, n = [], 0

    def traiter(question, attendu):
        nonlocal n
        if a.pause and n:
            print(f"\n(pause {a.pause:g} s)")
            time.sleep(a.pause)
        n += 1
        if a.debug:
            try:
                from app.ia import graphrag
                for n, p in enumerate(graphrag.get_engine().search.search(question), 1):
                    print(f"    [{n}] ({p.type}) {p.code} : {p.contenu[:110]}")
            except Exception as e:  # le debug ne doit jamais bloquer le test
                print(f"    (debug indisponible : {type(e).__name__})")
        reponse, trouve, sources = poser(question, assistant)
        afficher(n, question, attendu, reponse, trouve, sources)
        if "indisponible" in reponse.lower():
            print("  (service indisponible : limite Groq ? voir le log ci-dessus, utilisez --pause 20)")
        lignes.append((question, attendu, reponse, trouve, sources))

    for q, att in questions:
        traiter(q, att)

    if a.interactif:
        try:
            while True:
                q = input("\nQuestion (q = quitter)\n> ").strip()
                if q.lower() in ("q", "quit", "exit"):
                    break
                if len(q) < 3:
                    continue
                att = input("Réponse attendue (facultatif, Entrée pour passer)\n> ").strip()
                traiter(q, att)
        except (KeyboardInterrupt, EOFError):
            print()

    if a.out and lignes:
        ecrire_markdown(a.out, lignes)
        print(f"\nTableau écrit : {a.out}")
    nb_trouve = sum(1 for l in lignes if l[3])
    print(f"\nRésumé : {len(lignes)} question(s), {nb_trouve} répondue(s) avec sources, "
          f"{len(lignes) - nb_trouve} refusée(s).")


def cmd_agent(argv):
    """P3-03 : pose des messages à l'agent (choix d'outil, exécution, réponse). Prix, KPI et alertes : services de P4 (--simule pour les simuler)."""
    ap = argparse.ArgumentParser(prog="run_p3.py agent")
    ap.add_argument("message", nargs="*", help="un ou plusieurs messages entre guillemets")
    ap.add_argument("--interactif", action="store_true", help="saisir les messages un à un")
    ap.add_argument("--pause", type=float, default=0, help="secondes entre deux messages (limite Groq)")
    ap.add_argument("--simule", action="store_true", help="prix, KPI et alertes simulés (par défaut : services de P4)")
    a = ap.parse_args(argv)
    if not (os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")):
        sys.exit("Variable manquante : GROQ_API_KEY (ou LLM_API_KEY)")
    from app.ia.orchestrateur import get_orchestrateur

    agent = get_orchestrateur(simule=a.simule)

    def traiter(msg):
        r = agent.repondre(msg)
        print(f"\n> {msg}\n  outil={r.outil} statut={r.statut}" + (f" code={r.code}" if r.code else ""))
        print(f"  {r.reponse}")
        for src in r.sources:
            print("  source : " + " | ".join(x for x in (src.get("code"), src.get("libelle"), src.get("reference")) if x))

    if a.interactif or not a.message:
        try:
            while True:
                m = input("\nMessage (q = quitter)\n> ").strip()
                if m.lower() in ("q", "quit", "exit"):
                    break
                if m:
                    traiter(m)
        except (KeyboardInterrupt, EOFError):
            print()
        return
    for i, m in enumerate(a.message):
        if i and a.pause:
            time.sleep(a.pause)
        traiter(m)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help") or argv[0] not in ("questions", "notes", "agent"):
        print(__doc__)
        return
    if argv[0] == "questions":
        cmd_questions(argv[1:])
    elif argv[0] == "agent":
        cmd_agent(argv[1:])
    else:
        import check_extraction_live
        check_extraction_live.main(argv[1:])


if __name__ == "__main__":
    main()
