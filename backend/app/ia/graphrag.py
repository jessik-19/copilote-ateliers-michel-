"""P3 : GraphRAG sur le schéma Neo4j de P2 (HTTPS 443) avec Groq.
Cypher fixe et paramétré ; les sources viennent des propriétés source_* du graphe.
"""
import logging
import re
import unicodedata
from dataclasses import dataclass

from .llm import GroqLLM
from .neo4j_https import Neo4jHTTPS

log = logging.getLogger(__name__)

REFUS = "Je n'ai pas de source vérifiable dans le référentiel pour répondre à cette question."
INDISPONIBLE = "Le service de recherche est indisponible. Réessayez plus tard."
MAX_PASSAGES = 5
RELATIVE_MIN = 0.5  # un passage doit atteindre 50 % du meilleur score
CITATION = re.compile(r"[\[【]\s*(\d+(?:\s*[,;]\s*\d+)*)\s*[\]】]")

STOP = {"quel", "quelle", "quels", "quelles", "pour", "dans", "chez", "avec", "est", "sont",
        "des", "les", "une", "sur", "bruno", "comment", "avoir", "existe"}

CYPHER = """
CALL {
  MATCH (r:RegleRGE_TVA)
  RETURN r.code_regle AS code, r.categorie_regle AS libelle,
    r.source_reglementaire AS reference,
    'Règle '+r.code_regle+' : '+coalesce(r.categorie_regle,'')+
    '; Uw max='+coalesce(toString(r.seuil_uw_max),'non renseigné')+
    '; Delta R min='+coalesce(toString(r.delta_r_min),'non renseigné')+
    '; TVA='+coalesce(toString(r.taux_tva_applicable),'non renseigné')+
    '; majoration pose='+coalesce(toString(r.majoration_temps_pose_pct),'non renseigné') AS contenu,
    r.source_fichier AS fichier, r.source_onglet AS onglet, r.source_ligne AS ligne
  UNION ALL
  MATCH (f:Fournisseur)-[:A_NEGOCIE]->(a:AccordCadre)
  RETURN a.id_accord AS code, 'Accord fournisseur '+f.nom AS libelle,
    null AS reference,
    'Fournisseur '+f.nom+' ; accord actif='+coalesce(toString(a.accord_actif),'non renseigné')+
    '; remise %='+coalesce(toString(a.remise_negociee_pct),'non renseigné')+
    '; fin='+coalesce(toString(a.date_fin_accord),'non renseigné') AS contenu,
    a.source_fichier AS fichier, a.source_onglet AS onglet, a.source_ligne AS ligne
  UNION ALL
  MATCH (p:ProduitCatalogue)-[:FOURNI_PAR]->(f:Fournisseur)
  RETURN p.ref_produit AS code, p.designation AS libelle,
    p.source_catalogue AS reference,
    'Produit '+p.ref_produit+' ; '+p.designation+' ; fournisseur '+f.nom+
    '; prix vente HT='+coalesce(toString(p.prix_vente_base_ht),'non renseigné')+
    '; Uw='+coalesce(toString(p.coef_uw_therm),'non renseigné') AS contenu,
    p.source_fichier AS fichier, p.source_onglet AS onglet, p.source_ligne AS ligne
}
WITH code, libelle, reference, contenu, fichier, onglet, ligne
WHERE fichier IS NOT NULL AND onglet IS NOT NULL AND ligne IS NOT NULL
RETURN code, libelle, reference, contenu, fichier, onglet, ligne LIMIT 100
"""


@dataclass(frozen=True)
class Passage:
    code: str
    libelle: str
    reference: str
    contenu: str

    def source(self):
        return {"code": self.code, "libelle": self.libelle, "reference": self.reference}


def _normaliser(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _mots(question):
    mots = dict.fromkeys(re.findall(r"[a-z0-9]{3,}", _normaliser(question)))
    return [w for w in mots if w not in STOP][:10]


class Neo4jSearch:
    def __init__(self, client):
        self.client = client

    def search(self, question):
        words = _mots(question)
        if not words:
            return []
        q = _normaliser(question)
        docs = []
        for row in self.client.run(CYPHER):
            hay = _normaliser(" ".join(str(row.get(k) or "") for k in ("code", "libelle", "contenu")))
            docs.append((row, hay))
        # Mots rares = plus de poids (« accord » présent partout compte peu, « millet » beaucoup)
        df = {w: sum(1 for _, h in docs if w in h) for w in words}
        scored = []
        for row, hay in docs:
            score = sum(1 / df[w] for w in words if df[w] and w in hay)
            code = _normaliser(row.get("code") or "")
            if len(code) >= 3 and code in q:  # code exact cité dans la question
                score += 5
            if score:
                ref = f"{row['fichier']} | {row['onglet']} | ligne {row['ligne']}"
                if row.get("reference"):
                    ref += f" | {row['reference']}"
                scored.append((score, Passage(str(row["code"]), str(row["libelle"]),
                                              ref, str(row["contenu"]))))
        if not scored:
            return []
        scored.sort(key=lambda x: -x[0])
        top = scored[0][0]
        return [p for sc, p in scored if sc >= top * RELATIVE_MIN][:MAX_PASSAGES]


def _cites(answer, passages):
    """Passages réellement cités par le LLM ([1], [1, 2], 【1】). Sans citation valide : tous."""
    idx = {int(n) for grp in CITATION.findall(answer) for n in re.findall(r"\d+", grp)}
    cited = [p for i, p in enumerate(passages, 1) if i in idx]
    return cited or passages


class GraphRAG:
    def __init__(self, search, llm):
        self.search, self.llm = search, llm

    def repondre(self, question):
        from app import schemas

        def resp(trouve, texte, sources=()):
            return schemas.AskResponse(trouve=trouve, reponse=texte,
                                       sources=list(sources), origine="graphrag")

        if not isinstance(question, str) or not question.strip():
            return resp(False, REFUS)
        try:
            passages = self.search.search(question)
            if not passages:
                return resp(False, REFUS)
            answer = self.llm.answer(question, passages)
            if not answer or answer.upper().startswith("INSUFFISANT"):
                return resp(False, REFUS)
            return resp(True, answer, [schemas.Source(**p.source()) for p in _cites(answer, passages)])
        except (RuntimeError, OSError, ValueError, KeyError) as e:
            # Pas de clé ni de détail interne exposés au front.
            log.warning("GraphRAG indisponible : %s %s", type(e).__name__,
                    e if isinstance(e, RuntimeError) else getattr(e, "code", ""))
            return resp(False, INDISPONIBLE)


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = GraphRAG(Neo4jSearch(Neo4jHTTPS.from_env()), GroqLLM())
    return _engine
