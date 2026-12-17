"""P3-02 : extraction des notes de chantier -> fiche structurée pour /quotes/preview.

Le LLM ne fait qu'extraire (prompt : prompts/extraction_notes.txt, température 0).
Le code décide de tout le reste :
- une ref_produit n'est gardée que si elle existe dans le catalogue Neo4j (P2) ;
- l'âge du logement est calculé par le code (année de référence moins année de construction) ;
- un nom, une année ou une date absents de la note sont rejetés ;
- le nom du client est ramené au nom de la base (table client) ;
- la TVA et les prix ne sont jamais produits ici.

    from app.ia.extraction import extract_chantier_note, to_quote_request
    fiche = extract_chantier_note(note)        # ExtractionError(code, message) en cas d'échec
    envoi = to_quote_request(fiche)            # {"pret", "requete", "bloquants", "a_confirmer", ...}
"""
import json
import logging
import re
import unicodedata
from dataclasses import dataclass

from .agent import Agent, LLMError

log = logging.getLogger(__name__)

ANNEE_REFERENCE = 2026  # règle d'Ange Muriel : âge = 2026 moins l'année de construction
NOTE_MAX = 5000
USAGES = ("logement", "local_professionnel", "mixte")
TITRES = {"mme", "monsieur", "madame", "les", "des", "sci"}

CYPHER_CATALOGUE = """
MATCH (p:ProduitCatalogue)
OPTIONAL MATCH (p)-[:APPARTIENT_A]->(c:Categorie)
OPTIONAL MATCH (p)-[:FOURNI_PAR]->(f:Fournisseur)
RETURN p.ref_produit AS ref_produit, p.designation AS designation, p.alias AS alias,
       c.nom AS categorie, f.nom AS fournisseur
ORDER BY p.ref_produit
"""
CYPHER_CLIENTS = "MATCH (c:Client) RETURN c.nom AS nom ORDER BY c.nom"


class ExtractionError(RuntimeError):
    """Échec contrôlé. `code` : EMPTY_NOTE, NOTE_TOO_LONG, CATALOG_EMPTY, GRAPH_UNAVAILABLE,
    LLM_UNAVAILABLE, INVALID_LLM_OUTPUT (à mapper sur {"error": {"code", "message"}} côté API)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- catalogue
@dataclass(frozen=True)
class Produit:
    ref: str
    designation: str = ""
    categorie: str = ""
    fournisseur: str = ""
    alias: tuple = ()


class Catalogue:
    def __init__(self, produits):
        self.produits = list(produits)
        self.refs = {p.ref for p in self.produits}

    def texte(self):
        lignes = []
        for p in self.produits:
            parts = [p.ref, p.designation]
            if p.categorie:
                parts.append(f"catégorie : {p.categorie}")
            if p.fournisseur:
                parts.append(f"fournisseur : {p.fournisseur}")
            if p.alias:
                parts.append("alias : " + ", ".join(p.alias))
            lignes.append(" | ".join(x for x in parts if x))
        return "\n".join(lignes)

    @classmethod
    def depuis_neo4j(cls, client):
        vus = {}
        for r in client.run(CYPHER_CATALOGUE):
            ref = r.get("ref_produit")
            if ref and str(ref) not in vus:
                alias = r.get("alias") or []
                vus[str(ref)] = Produit(
                    str(ref), str(r.get("designation") or ""), str(r.get("categorie") or ""),
                    str(r.get("fournisseur") or ""),
                    tuple(str(a) for a in alias) if isinstance(alias, list) else (str(alias),))
        return cls(vus.values())


# ---------------------------------------------------------------- agent
class ExtractionAgent(Agent):
    prompt_name = "extraction_notes"
    max_tokens = 2000

    def extract(self, note, texte_catalogue):
        return self.chat(f"CATALOGUE :\n{texte_catalogue}\n\nNOTE :\n{note}")


# ---------------------------------------------------------------- validation par le code
def _norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _texte(v):
    return v.strip() or None if isinstance(v, str) else None


def _entier(v, mini, maxi):
    if isinstance(v, bool):
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, str) and v.strip().isdigit():
        v = int(v.strip())
    return v if isinstance(v, int) and mini <= v <= maxi else None


def _booleen(v):
    return v if isinstance(v, bool) else None


def _json_depuis_texte(texte):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texte or "").strip(), flags=re.I)
    i, j = t.find("{"), t.rfind("}")
    if i == -1 or j <= i:
        raise ExtractionError("INVALID_LLM_OUTPUT", "La réponse du modèle n'est pas un JSON.")
    try:
        data = json.loads(t[i:j + 1])
    except ValueError:
        raise ExtractionError("INVALID_LLM_OUTPUT", "La réponse du modèle n'est pas un JSON valide.") from None
    if not isinstance(data, dict):
        raise ExtractionError("INVALID_LLM_OUTPUT", "La réponse du modèle n'est pas un objet JSON.")
    return data


def _tokens_client(nom):
    return {t for t in re.findall(r"[a-z0-9]{3,}", _norm(nom)) if t not in TITRES}


def _resoudre_client(nom, clients, note_norm, infos):
    """Nom absent de la note -> rejeté. Sinon ramené au nom de la base s'il y correspond une seule fois."""
    if not nom:
        return None
    toks = _tokens_client(nom)
    if not toks or not any(t in note_norm for t in toks):
        return None
    if not clients:
        return nom
    candidats = [c for c in clients if toks <= _tokens_client(c)]
    if len(candidats) == 1:
        return candidats[0]
    infos.append(f"client {'ambigu dans' if candidats else 'absent de'} la base : {nom}")
    return nom


GARDER = re.compile(r"\b(garder|garde|conserver|conserve|laisser|laisse|reste|restent)\b")
MOTS_FAIBLES = {"avec", "dans", "pour", "sans"}


def _a_conserver(desc, note_norm):
    """Vrai si l'ouvrage décrit est, dans la note, ce que le client veut GARDER (ce n'est pas une ligne à chiffrer)."""
    mots = [m for m in re.findall(r"[a-z]{4,}", _norm(desc)) if m not in MOTS_FAIBLES]
    if not mots:
        return False
    for phrase in re.split(r"[\n.;]", note_norm):
        trouves = [m for m in mots if m[:5] in phrase]
        if len(trouves) >= min(2, len(mots)) and GARDER.search(phrase):
            return True
    return False


def _client_unique_dans_la_note(clients, note_norm):
    """Un client de la base dont tous les mots distinctifs sont dans la note, s'il n'y en a qu'un seul."""
    mots_note = set(re.findall(r"[a-z0-9]{3,}", note_norm))
    trouves = [c for c in clients if _tokens_client(c) and _tokens_client(c) <= mots_note]
    return trouves[0] if len(trouves) == 1 else None


def _ajouter(infos, texte, motif):
    if not any(re.search(motif, _norm(i)) for i in infos):
        infos.append(texte)


def normaliser(raw, note, catalogue, clients=(), annee_reference=ANNEE_REFERENCE):
    """Transforme la sortie brute du LLM en fiche validée. Aucune valeur n'est inventée."""
    note_norm = _norm(note)
    infos = []

    client = _resoudre_client(_texte(raw.get("client")), clients, note_norm, infos)
    if client is None and clients:  # le LLM a oublié un nom pourtant écrit dans la note
        client = _client_unique_dans_la_note(clients, note_norm)

    annee = _entier(raw.get("annee_construction"), 1800, annee_reference)
    if annee is not None and str(annee) not in note:
        annee = None
    if annee is not None:
        age = annee_reference - annee
    else:
        age = _entier(raw.get("age_logement_ans"), 0, 500)
        if age is not None and str(age) not in note:
            age = None

    usage = raw.get("usage") if raw.get("usage") in USAGES else None
    etage = _entier(raw.get("etage"), 0, 60)
    if etage is None and re.search(r"\b(maison|pavillon)\b", note_norm) and not re.search(r"etage|niveau", note_norm):
        etage = 0  # règle 5 du prompt : une maison vaut 0, appliquée par le code pour ne pas dépendre du LLM
    ascenseur = _booleen(raw.get("ascenseur"))
    hyper_centre = _booleen(raw.get("hyper_centre"))

    date_visite = _texte(raw.get("date_visite"))
    if date_visite and date_visite not in note:
        date_visite = None
    ville = _texte(raw.get("ville_chantier"))
    if ville and _norm(ville) not in note_norm:
        ville = None

    lignes = []
    for brut in raw.get("lignes") or []:
        if not isinstance(brut, dict):
            continue
        ref = _texte(brut.get("ref_produit"))
        desc = _texte(brut.get("description"))
        if ref is not None and ref not in catalogue.refs:
            infos.append(f"référence inconnue du catalogue ignorée : {ref}")
            desc, ref = desc or f"produit hors catalogue ({ref})", None
        if ref is None and not desc:
            continue
        qte = _entier(brut.get("quantite"), 1, 100)
        if ref is None and qte is None and desc and _a_conserver(desc, note_norm):
            infos.append(f"à conserver, non chiffré : {desc} (garder l'existant ou le refaire ?)")
            continue
        ligne = {"ref_produit": ref, "quantite": qte, "depose_totale": _booleen(brut.get("depose_totale"))}
        if ref is None:
            ligne["description"] = desc
            infos.append(f"produit à identifier ou à chiffrer : {desc}")
        if qte is None:
            infos.append(f"quantité non précisée : {ref or desc}")
        lignes.append(ligne)

    llm_infos = [t for t in (_texte(x) for x in (raw.get("informations_manquantes") or [])) if t]
    infos = llm_infos[:20] + infos

    if client is None:
        _ajouter(infos, "nom du client", r"client")
    if age is None and usage != "local_professionnel":
        _ajouter(infos, "âge du logement", r"\bage\b|annee de construction|anciennete")
    if usage is None:
        _ajouter(infos, "usage : logement ou local professionnel", r"usage|local")
    if etage is None:
        _ajouter(infos, "étage et ascenseur", r"etage")
    elif etage >= 2 and ascenseur is None:
        _ajouter(infos, "ascenseur : oui ou non", r"ascenseur")
    if hyper_centre is None:
        _ajouter(infos, "hyper-centre ou non", r"hyper|\babf\b|centre")
    if ville is None:
        _ajouter(infos, "ville du chantier", r"\bville\b")

    vus, uniques = set(), []
    for i in infos:
        if _norm(i) not in vus:
            vus.add(_norm(i))
            uniques.append(i)

    return {
        "statut": "a_valider",
        "client": client,
        "age_logement_ans": age,
        "usage": usage,
        "etage": etage,
        "ascenseur": ascenseur,
        "hyper_centre": hyper_centre,
        "ville_chantier": ville,
        "date_visite": date_visite,
        "lignes": lignes,
        "informations_manquantes": uniques,
        "remarques": _texte(raw.get("remarques")),
    }


# ---------------------------------------------------------------- extracteur
class Extracteur:
    def __init__(self, agent, catalogue, clients=(), annee_reference=ANNEE_REFERENCE):
        self.agent, self.catalogue = agent, catalogue
        self.clients, self.annee_reference = tuple(clients), annee_reference

    def extraire(self, note):
        if not isinstance(note, str) or not note.strip():
            raise ExtractionError("EMPTY_NOTE", "La note est vide.")
        if len(note) > NOTE_MAX:
            raise ExtractionError("NOTE_TOO_LONG", f"La note dépasse {NOTE_MAX} caractères.")
        if not self.catalogue.refs:
            raise ExtractionError("CATALOG_EMPTY", "Le catalogue produits est vide : graphe non chargé ?")
        try:
            texte = self.agent.extract(note, self.catalogue.texte())
        except (LLMError, OSError, ValueError, KeyError) as e:
            log.warning("Extraction indisponible : %s %s", type(e).__name__,
                        e if isinstance(e, RuntimeError) else getattr(e, "code", ""))
            raise ExtractionError(
                "LLM_UNAVAILABLE", "Le service d'extraction est indisponible. Réessayez plus tard.") from None
        return normaliser(_json_depuis_texte(texte), note, self.catalogue, self.clients,
                          self.annee_reference)


_extracteur = None


def get_extractor():
    global _extracteur
    if _extracteur is None:
        from .neo4j_https import Neo4jHTTPS

        try:
            client = Neo4jHTTPS.from_env()
            catalogue = Catalogue.depuis_neo4j(client)
            clients = [str(r["nom"]) for r in client.run(CYPHER_CLIENTS) if r.get("nom")]
        except (RuntimeError, OSError, KeyError, ValueError) as e:
            log.warning("Graphe indisponible : %s", type(e).__name__)
            raise ExtractionError("GRAPH_UNAVAILABLE", "Le graphe est indisponible. Réessayez plus tard.") from None
        _extracteur = Extracteur(ExtractionAgent(), catalogue, clients)
    return _extracteur


def extract_chantier_note(note):
    """Point d'entrée P3-02 : note libre -> fiche structurée (voir `normaliser` pour les champs)."""
    return get_extractor().extraire(note)


# ---------------------------------------------------------------- vers /quotes/preview (P4)
def to_quote_request(fiche):
    """Adapte la fiche au contrat QuotePreviewRequest de P4 (app/schemas.py).

    `pret` est False tant qu'une valeur obligatoire manque (client, âge, usage valide, ligne chiffrable).
    Les valeurs null que le contrat remplace par un défaut sont listées dans `a_confirmer`
    pour que Bruno les valide : rien n'est supposé en silence.
    """
    bloquants, a_confirmer, exclues, lignes = [], [], [], []
    if not fiche.get("client"):
        bloquants.append("nom du client")
    if fiche.get("age_logement_ans") is None:
        bloquants.append("âge du logement")
    if fiche.get("usage") == "mixte":
        bloquants.append("usage mixte (logements et local professionnel) : séparer en deux pré-devis")
    elif fiche.get("usage") not in ("logement", "local_professionnel"):
        bloquants.append("usage : logement ou local professionnel")

    for l in fiche.get("lignes") or []:
        nom = l.get("ref_produit") or l.get("description") or "ligne sans nom"
        if l.get("ref_produit") is None:
            exclues.append(f"{nom} : produit hors catalogue, à chiffrer à la main")
        elif l.get("quantite") is None:
            exclues.append(f"{nom} : quantité non précisée")
        else:
            lignes.append({"ref_produit": l["ref_produit"], "quantite": l["quantite"],
                           "depose_totale": bool(l.get("depose_totale"))})
            if l.get("depose_totale") is None:
                a_confirmer.append(f"{nom} : dépose totale non précisée (pose en rénovation retenue)")
    if not lignes:
        bloquants.append("aucune ligne chiffrable")

    for cle, texte in (("etage", "étage non précisé (0 retenu)"),
                       ("ascenseur", "ascenseur non précisé (non retenu)"),
                       ("hyper_centre", "hyper-centre non précisé (non retenu)")):
        if fiche.get(cle) is None:
            a_confirmer.append(texte)

    pret = not bloquants
    requete = None
    if pret:
        requete = {
            "chantier": {
                "client": fiche["client"],
                "age_logement_ans": fiche["age_logement_ans"],
                "usage": fiche["usage"],
                "etage": fiche["etage"] if fiche.get("etage") is not None else 0,
                "ascenseur": bool(fiche.get("ascenseur")),
                "hyper_centre": bool(fiche.get("hyper_centre")),
            },
            "lignes": lignes,
        }
    return {"pret": pret, "requete": requete, "bloquants": bloquants,
            "a_confirmer": a_confirmer, "lignes_exclues": exclues}
