"""Vérification de P3-02 sur des notes ou mémos, avec le vrai graphe et le vrai LLM.

Depuis backend/ (PowerShell) :

    python scripts/check_extraction_live.py                          # les 4 notes du projet
    python scripts/check_extraction_live.py --note note_02           # une note du dossier par son nom
    python scripts/check_extraction_live.py --fichier "C:\\chemin\\memo.txt"      # un mémo, n'importe où
    python scripts/check_extraction_live.py --fichier memo1.txt memo2.txt         # plusieurs, un par un
    python scripts/check_extraction_live.py --dossier "C:\\mes\\memos"            # tous les .txt d'un dossier
    python scripts/check_extraction_live.py --interactif             # saisie une à une (chemin ou texte collé)

Options : --pause 20 (secondes entre deux notes, évite l'erreur 429 de Groq), --out fiches.json,
--clients "M. et Mme Gaudin;Mme Pasquier;..." (noms de la table client SQL si Neo4j a d'autres noms).

Si le fichier s'appelle note_01 à note_04, la fiche est comparée à tests/data/extraction_attendu.json
(vérité de terrain d'Ange Muriel). Sinon : relecture humaine.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    load_dotenv()
except ImportError:
    pass

from app.ia import extraction as ex  # noqa: E402
from app.ia.neo4j_https import Neo4jHTTPS  # noqa: E402

NOTES_DIR = ROOT / "data" / "raw" / "05-Notes-de-chantier"
ATTENDU = Path(__file__).resolve().parents[1] / "tests" / "data" / "extraction_attendu.json"
CHAMPS = ("client", "age_logement_ans", "usage", "etage", "ascenseur", "hyper_centre")


# ---------------------------------------------------------------- lecture des notes
def resoudre_chemin(texte, dossier=None):
    """Chemin saisi (guillemets du glisser-déposer acceptés) -> Path existant, ou None.
    Un simple nom (« note_02 », « memo.txt ») est cherché aussi dans le dossier des notes."""
    brut = (texte or "").strip().strip('"').strip("'")
    if not brut or "\n" in brut:
        return None
    dossier = dossier or NOTES_DIR
    candidats = [Path(brut).expanduser(), dossier / brut, dossier / f"{brut}.txt"]
    for p in candidats:
        try:
            if p.is_file():
                return p
        except OSError:  # texte collé trop long ou caractères interdits pour un chemin
            return None
    return None


def lire_fichier(chemin):
    data = Path(chemin).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def saisir_interactif(dossier=None):
    """Une note par appel : (nom, texte), ou None pour quitter."""
    while True:
        ligne = input("\nChemin d'un mémo (.txt), ou texte à coller (finir par une ligne vide), q = quitter\n> ").strip()
        if not ligne:
            continue
        if ligne.lower() in ("q", "quit", "exit"):
            return None
        chemin = resoudre_chemin(ligne, dossier)
        if chemin:
            return chemin.stem, lire_fichier(chemin)
        lignes = [ligne]
        while True:
            try:
                suite = input()
            except EOFError:
                break
            if not suite.strip():
                break
            lignes.append(suite)
        return "saisie", "\n".join(lignes)


# ---------------------------------------------------------------- comparaison
def cle_ligne(l):
    return (l.get("ref_produit") or "", l.get("quantite") or 0, str(l.get("depose_totale")))


def comparer(fiche, att):
    ecarts = []
    for k in CHAMPS:
        if fiche.get(k) != att.get(k):
            ecarts.append(f"{k} : obtenu {fiche.get(k)!r}, attendu {att.get(k)!r}")
    a, b = sorted(map(cle_ligne, fiche["lignes"])), sorted(map(cle_ligne, att["lignes"]))
    if a != b:
        ecarts.append(f"lignes : obtenu {a}, attendu {b}")
    return ecarts


def traiter(nom, note, extracteur, attendu, resultats):
    """Extrait une note, affiche la fiche et la comparaison. Renvoie le nombre d'écarts."""
    print(f"\n===== {nom}")
    try:
        fiche = extracteur.extraire(note)
    except ex.ExtractionError as e:
        print(f"  ERREUR {e.code} : {e}")
        if e.code == "LLM_UNAVAILABLE":
            print("  (limite Groq ? attendez 20 à 60 s ou utilisez --pause 20)")
        return 1
    cle = nom
    while cle in resultats:  # plusieurs saisies de même nom
        cle += "_bis"
    resultats[cle] = fiche
    print(json.dumps(fiche, ensure_ascii=False, indent=2))

    nb = 0
    if nom in attendu:
        ecarts = comparer(fiche, attendu[nom])
        nb = len(ecarts)
        print("  Champs structurés :", "IDENTIQUES à la vérité de terrain" if not ecarts else f"{nb} écart(s)")
        for e in ecarts:
            print("   ✗", e)
        print("  informations_manquantes (obtenu / attendu, à relire) :")
        for i in fiche["informations_manquantes"]:
            print("   obtenu  -", i)
        for i in attendu[nom]["informations_manquantes"]:
            print("   attendu -", i)
    else:
        print("  Pas de vérité de terrain pour ce mémo : relecture humaine.")
    envoi = ex.to_quote_request(fiche)
    print("  Pré-devis possible :", "OUI" if envoi["pret"] else f"NON, bloquants : {envoi['bloquants']}")
    for a in envoi["a_confirmer"]:
        print("   à confirmer :", a)
    return nb


# ---------------------------------------------------------------- programme
def main(argv=None):
    ap = argparse.ArgumentParser(description="Test live de l'extraction des notes de chantier (P3-02)")
    ap.add_argument("--fichier", nargs="+", metavar="CHEMIN", help="un ou plusieurs mémos .txt, n'importe où")
    ap.add_argument("--dossier", metavar="CHEMIN", help=f"dossier des mémos (défaut : {NOTES_DIR})")
    ap.add_argument("--note", help="nom d'une note du dossier, par exemple note_02")
    ap.add_argument("--interactif", action="store_true", help="saisir les mémos un par un")
    ap.add_argument("--pause", type=float, default=0, help="secondes d'attente entre deux notes")
    ap.add_argument("--out", help="enregistre les fiches produites dans ce fichier JSON")
    ap.add_argument("--clients", help="noms de la table client SQL, séparés par des points-virgules")
    a = ap.parse_args(argv)

    manquantes = [k for k in ("NEO4J_URI", "NEO4J_PASSWORD") if not os.getenv(k)]
    if not (os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")):
        manquantes.append("GROQ_API_KEY (ou LLM_API_KEY)")
    if manquantes:
        sys.exit("Variables manquantes : " + ", ".join(manquantes))

    dossier = Path(a.dossier.strip().strip('"')) if a.dossier else NOTES_DIR

    # liste des notes à traiter : (nom, texte) lues avant de contacter Neo4j / le LLM
    notes = []
    for chemin in a.fichier or []:
        p = resoudre_chemin(chemin, dossier)
        if not p:
            sys.exit(f"Fichier introuvable : {chemin}")
        notes.append((p.stem, lire_fichier(p)))
    if a.note:
        p = resoudre_chemin(a.note, dossier)
        if not p:
            sys.exit(f"Note introuvable dans {dossier} : {a.note}")
        notes.append((p.stem, lire_fichier(p)))
    if not notes and not a.interactif:
        fichiers = sorted(dossier.glob("*.txt"))
        if not fichiers:
            sys.exit(f"Aucun .txt dans {dossier}. Utilisez --fichier, --dossier ou --interactif.")
        notes = [(p.stem, lire_fichier(p)) for p in fichiers]

    client = Neo4jHTTPS.from_env()
    catalogue = ex.Catalogue.depuis_neo4j(client)
    clients = ([c.strip() for c in a.clients.split(";") if c.strip()] if a.clients
               else [str(r["nom"]) for r in client.run(ex.CYPHER_CLIENTS) if r.get("nom")])
    agent = ex.ExtractionAgent()
    print(f"LLM : modèle={agent.model} base={agent.base}")
    print(f"Catalogue : {len(catalogue.refs)} produits")
    print(f"Clients : {clients}")

    extracteur = ex.Extracteur(agent, catalogue, clients)
    attendu = json.loads(ATTENDU.read_text(encoding="utf-8"))
    resultats, nb_ecarts, nb_notes = {}, 0, 0

    def suivante(prem):
        if a.pause and not prem:
            print(f"\n(pause {a.pause:g} s)")
            time.sleep(a.pause)

    for nom, texte in notes:
        suivante(nb_notes == 0)
        nb_ecarts += traiter(nom, texte, extracteur, attendu, resultats)
        nb_notes += 1

    if a.interactif:
        try:
            while True:
                saisie = saisir_interactif(dossier)
                if saisie is None:
                    break
                suivante(nb_notes == 0)
                nb_ecarts += traiter(saisie[0], saisie[1], extracteur, attendu, resultats)
                nb_notes += 1
        except (KeyboardInterrupt, EOFError):
            print()

    if a.out:
        Path(a.out).write_text(json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8")
        print("\nFiches enregistrées :", a.out)
    print(f"\nRésumé : {nb_notes} note(s) traitée(s), {nb_ecarts} écart(s) ou erreur(s) par rapport à la vérité de terrain.")


if __name__ == "__main__":
    main()
