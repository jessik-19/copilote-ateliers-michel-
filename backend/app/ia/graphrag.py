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
MAX_LIGNES = 2000  # doit rester égal au LIMIT de CYPHER ; 100 devis (devis.csv) saturaient l'ancienne limite de 100
MAX_PASSAGES = 10  # les sources affichées sont uniquement les passages cités par le LLM
RELATIVE_MIN = 0.5  # un passage doit atteindre 50 % du meilleur score de son type
TYPE_MIN = 0.1  # un type dont le meilleur score est < 10 % du meilleur global n'est que du bruit générique
MAX_PAR_TYPE = 3  # par type, sauf accords (la question « tous les accords » en exige 5)
MAX_PAR_TYPE_ACCORD = 6
ORDRE_TYPES = {"regle": 0, "accord": 1, "chantier": 2, "devis": 3, "facture": 4, "produit": 5}
POIDS_MAX = 0.5  # un mot rare (nom de client, n° de pièce) ne doit pas écraser tous les autres
CITATION = re.compile(r"[\[【]\s*(\d+(?:\s*[,;]\s*\d+)*)\s*[\]】]")

STOP = {"quel", "quelle", "quels", "quelles", "pour", "dans", "chez", "avec", "est", "sont",
        "des", "les", "une", "sur", "bruno", "comment", "avoir", "existe", "nos", "vos", "nous"}

CYPHER = """
CALL {
  MATCH (r:RegleRGE_TVA)
  RETURN r.code_regle AS code, 'regle' AS type, r.categorie_regle AS libelle,
    r.source_reglementaire AS reference,
    'Règle '+r.code_regle+' : '+coalesce(r.categorie_regle,'')+
    '; Uw max='+coalesce(toString(r.seuil_uw_max),'non renseigné')+
    '; Delta R min='+coalesce(toString(r.delta_r_min),'non renseigné')+
    '; TVA='+coalesce(toString(r.taux_tva_applicable),'non renseigné')+
    '; majoration pose='+coalesce(toString(r.majoration_temps_pose_pct),'non renseigné')+'; '+
    reduce(s = '', k IN [k IN keys(r) WHERE NOT k STARTS WITH 'source_' AND NOT k IN ['code_regle',
        'categorie_regle', 'seuil_uw_max', 'delta_r_min', 'taux_tva_applicable', 'majoration_temps_pose_pct']] |
      s + replace(k, '_', ' ') + '=' + toString(r[k]) + '; ') AS contenu,
    r.source_fichier AS fichier, r.source_onglet AS onglet, r.source_ligne AS ligne
  UNION ALL
  MATCH (f:Fournisseur)-[:A_NEGOCIE]->(a:AccordCadre)
  RETURN a.id_accord AS code, 'accord' AS type, 'Accord fournisseur '+f.nom AS libelle,
    null AS reference,
    'Fournisseur '+f.nom+' ; accord actif='+coalesce(toString(a.accord_actif),'non renseigné')+
    '; remise %='+coalesce(toString(a.remise_negociee_pct),'non renseigné')+
    '; fin='+coalesce(toString(a.date_fin_accord),'non renseigné') AS contenu,
    a.source_fichier AS fichier, a.source_onglet AS onglet, a.source_ligne AS ligne
  UNION ALL
  MATCH (p:ProduitCatalogue)-[:FOURNI_PAR]->(f:Fournisseur)
  RETURN p.ref_produit AS code, 'produit' AS type, p.designation AS libelle,
    p.source_catalogue AS reference,
    'Produit '+p.ref_produit+' ; '+p.designation+' ; fournisseur '+f.nom+
    '; prix vente HT='+coalesce(toString(p.prix_vente_base_ht),'non renseigné')+
    '; Uw='+coalesce(toString(p.coef_uw_therm),'non renseigné') AS contenu,
    p.source_fichier AS fichier, p.source_onglet AS onglet, p.source_ligne AS ligne
  UNION ALL
  MATCH (c:Client)-[:A_RECU_DEVIS]->(d:Devis)
  RETURN d.num_devis AS code, 'devis' AS type, 'Devis '+d.num_devis+' ('+c.nom+')' AS libelle,
    null AS reference,
    'Devis '+d.num_devis+' ; client '+c.nom+' ; '+
    reduce(s = '', k IN [k IN keys(d) WHERE NOT k STARTS WITH 'source_' AND k <> 'num_devis'] |
      s + replace(k, '_', ' ') + '=' + toString(d[k]) + '; ') AS contenu,
    d.source_fichier AS fichier, d.source_onglet AS onglet, d.source_ligne AS ligne
  UNION ALL
  MATCH (f:Fournisseur)-[:A_EMIS]->(x:FactureFournisseur)
  RETURN x.num_facture AS code, 'facture' AS type, 'Facture '+x.num_facture+' ('+f.nom+')' AS libelle,
    null AS reference,
    'Facture fournisseur '+x.num_facture+' ; fournisseur '+f.nom+' ; '+
    reduce(s = '', k IN [k IN keys(x) WHERE NOT k STARTS WITH 'source_' AND k <> 'num_facture'] |
      s + replace(k, '_', ' ') + '=' + toString(x[k]) + '; ') AS contenu,
    x.source_fichier AS fichier, x.source_onglet AS onglet, x.source_ligne AS ligne
  UNION ALL
  MATCH (h:Chantier)
  OPTIONAL MATCH (cl:Client)-[:POSSEDE]->(h)
  RETURN h.id_chantier AS code, 'chantier' AS type, 'Chantier '+h.id_chantier AS libelle,
    null AS reference,
    'Chantier '+h.id_chantier+
    CASE WHEN cl IS NULL THEN '' ELSE ' ; client '+cl.nom END+' ; '+
    reduce(s = '', k IN [k IN keys(h) WHERE NOT k STARTS WITH 'source_' AND k <> 'id_chantier'] |
      s + replace(k, '_', ' ') + '=' + toString(h[k]) + '; ') AS contenu,
    h.source_fichier AS fichier, h.source_onglet AS onglet, h.source_ligne AS ligne
}
WITH type, code, libelle, reference, contenu, fichier, onglet, ligne
WHERE fichier IS NOT NULL
RETURN DISTINCT type, code, libelle, reference, contenu, fichier, onglet, ligne LIMIT 2000
"""


@dataclass(frozen=True)
class Passage:
    code: str
    libelle: str
    reference: str
    contenu: str
    type: str = "autre"

    def source(self):
        return {"code": self.code, "libelle": self.libelle, "reference": self.reference}


def _passage(row):
    ref = " | ".join(x for x in (str(row["fichier"]),
                                  row.get("onglet") and str(row["onglet"]),
                                  row.get("ligne") is not None and f"ligne {row['ligne']}") if x)
    if row.get("reference"):
        ref += f" | {row['reference']}"
    return Passage(str(row["code"]), str(row["libelle"]), ref, str(row["contenu"]),
                   str(row.get("type") or "autre"))


def _normaliser(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _mots(question):
    mots = dict.fromkeys(re.findall(r"[a-z0-9]{3,}", _normaliser(question)))
    # Pluriel simple : « accords » -> « accord », « remises » -> « remise »
    mots = dict.fromkeys(w[:-1] if len(w) > 4 and w[-1] in "sx" else w for w in mots if w not in STOP)
    return list(mots)[:10]


class Neo4jSearch:
    def __init__(self, client):
        self.client = client

    def search(self, question):
        words = _mots(question)
        if not words:
            return []
        q = _normaliser(question)
        docs = []
        rows = list(self.client.run(CYPHER))
        if len(rows) >= MAX_LIGNES:  # la requête est tronquée : les derniers types (factures, chantiers) manqueraient
            log.warning("GraphRAG : %d lignes lues (limite atteinte), des nœuds peuvent manquer", len(rows))
        for row in rows:
            hay = _normaliser(" ".join(str(row.get(k) or "") for k in ("code", "libelle", "contenu")))
            docs.append((row, hay))
        # Mots rares = plus de poids (« accord » présent partout compte peu, « millet » beaucoup)
        df = {w: sum(1 for _, h in docs if w in h) for w in words}
        scored = []
        for row, hay in docs:
            score = sum(min(1 / df[w], POIDS_MAX) for w in words if df[w] and w in hay)
            code = _normaliser(row.get("code") or "")
            if len(code) >= 3 and code in q:  # code exact cité dans la question
                score += 5
            if score:
                scored.append((score, _passage(row)))
        if not scored:
            return []
        vus, uniques = set(), []
        for sc, p in sorted(scored, key=lambda x: -x[0]):  # relations A_EMIS/A_RECU_DEVIS en double
            if (p.code, p.contenu) not in vus:
                vus.add((p.code, p.contenu))
                uniques.append((sc, p))
        scored = uniques
        # Meilleurs passages de CHAQUE type (règle, accord, produit, devis, facture, chantier) :
        # un type très bavard (chantiers, factures) ne doit pas masquer la règle qui répond.
        tops = {}
        for sc, p in scored:
            tops.setdefault(p.type, sc)
        meilleur = scored[0][0]
        choisis, par_type = [], {}
        for sc, p in scored:
            if sc < tops[p.type] * RELATIVE_MIN or tops[p.type] < meilleur * TYPE_MIN:
                continue
            if par_type.get(p.type, 0) >= (MAX_PAR_TYPE_ACCORD if p.type == "accord" else MAX_PAR_TYPE):
                continue
            par_type[p.type] = par_type.get(p.type, 0) + 1
            choisis.append(p)
        choisis = choisis[:MAX_PASSAGES]
        # Saut de graphe : un chantier ou un devis qui cite un code (« regle applicable=TVA-NEUF-AGENC-06 »)
        # entraîne la fiche de ce code, même si la question n'en partage aucun mot.
        deja = {(p.code, p.contenu) for p in choisis}
        texte = " ".join(_normaliser(p.contenu) for p in choisis)
        for row, _ in docs:
            code = _normaliser(row.get("code") or "")
            if len(code) >= 6 and code in texte and (str(row["code"]), str(row["contenu"])) not in deja:
                choisis.append(_passage(row))
                deja.add((str(row["code"]), str(row["contenu"])))
        # Les fiches de référence (règles, accords) passent en premier ; tri stable : l'ordre de score
        # est conservé dans chaque type et les fiches ajoutées par saut de graphe restent derrière.
        choisis.sort(key=lambda p: ORDRE_TYPES.get(p.type, 9))
        return choisis[:MAX_PASSAGES]


def _cites(answer, passages):
    """Passages réellement cités par le LLM ([1], [1, 2], 【1】). Sans citation valide : tous."""
    idx = {int(n) for grp in CITATION.findall(answer) for n in re.findall(r"\d+", grp)}
    cited = [p for i, p in enumerate(passages, 1) if i in idx]
    return cited or passages


def _renumeroter(answer, passages):
    """Renumérote les [n] du texte pour qu'ils suivent la liste des sources affichées (seuls les passages cités,
    dans l'ordre des passages). Retourne (texte, passages cités). Sans citation valide : texte inchangé, tous les passages."""
    cites = _cites(answer, passages)
    if cites is passages or len(cites) == len(passages) and all(a is b for a, b in zip(cites, passages)):
        return answer, cites
    nouveau = {passages.index(p) + 1: i for i, p in enumerate(cites, 1)}

    def remplacer(m):
        brut = m.group(0)
        return re.sub(r"\d+", lambda n: str(nouveau.get(int(n.group(0)), n.group(0))), brut)

    return CITATION.sub(remplacer, answer), cites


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
            texte, cites = _renumeroter(answer, passages)
            return resp(True, texte, [schemas.Source(**p.source()) for p in cites])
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
