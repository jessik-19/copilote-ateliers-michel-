"""P3-03 : agent avec outils. demande -> sélection d'un outil -> exécution -> réponse contrôlée.

Principe de sécurité : le LLM ne fait que CHOISIR un outil (JSON, température 0). Le code
  - valide le nom de l'outil et ses arguments (le message de l'utilisateur est transmis tel quel,
    le LLM ne peut pas le réécrire) ;
  - exécute l'outil (graphe, extraction + calcul de prix, KPI, alertes) ;
  - rédige la réponse à partir du résultat de l'outil, en code : aucun chiffre ne passe par le LLM.
Sans outil adapté, sans source ou en cas d'erreur, la réponse est un refus ou une erreur contrôlée.
"""
import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal

from .agent import Agent, LLMError
from .outils import ArgumentsInvalides, OutilError, lire, outils_par_defaut, outils_reels

log = logging.getLogger(__name__)

MIN_MESSAGE = 3
MAX_MESSAGE = 1000
HORS_PERIMETRE = ("Je ne peux pas répondre à cette demande avec mes outils (référentiel, pré-devis, "
                  "indicateurs, alertes).")
SANS_SOURCE = "Je n'ai pas de source vérifiable dans le référentiel pour répondre à cette question."
INDISPONIBLE = "Le service est indisponible. Réessayez plus tard."
ECHEC_OUTIL = "L'outil demandé a échoué. Réessayez plus tard ou contactez l'équipe."

# statut : answered | no_source | needs_info | refused | error
_PERIODE = re.compile(r"\d{4}(-T[1-4]|-(0[1-9]|1[0-2]))?")  # mêmes formats que GET /kpis


@dataclass
class ReponseAgent:
    statut: str
    reponse: str
    outil: str | None = None
    sources: list = field(default_factory=list)
    donnees: dict | None = None  # résultat brut de l'outil (pour l'API et les tests, jamais réécrit)
    code: str | None = None  # code d'erreur contrôlée

    def to_dict(self):
        return {"statut": self.statut, "reponse": self.reponse, "outil": self.outil,
                "sources": self.sources, "donnees": self.donnees, "code": self.code}


class SelecteurOutil(Agent):
    prompt_name = "agent_outils"
    max_tokens = 120

    def choisir(self, message, outils):
        liste = "\n".join(o.resume() for o in outils.values())
        return self.chat(f"OUTILS DISPONIBLES :\n{liste}\n\nMESSAGE :\n{message}")


# ------------------------------------------------------------------ lecture du choix du LLM
def _choix(texte):
    """(nom, arguments) lus dans la réponse du LLM ; (None, {}) si illisible."""
    import json
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texte or "").strip(), flags=re.I)
    i, j = t.find("{"), t.rfind("}")
    if i == -1 or j <= i:
        return None, {}
    try:
        data = json.loads(t[i:j + 1])
    except ValueError:
        return None, {}
    if not isinstance(data, dict):
        return None, {}
    args = data.get("arguments")
    return str(data.get("outil") or "").strip(), args if isinstance(args, dict) else {}


# ------------------------------------------------------------------ mise en forme (en code)
def _nombre(v):
    return Decimal(str(v))


def _eur(v):
    s = f"{_nombre(v):,.2f}".replace(",", " ").replace(".", ",")
    return f"{s} €"


def _pct(v):
    return f"{_nombre(v):.1f}".replace(".", ",") + " %"


def _simule(donnees):
    return " (données simulées, V1)" if str(lire(donnees, "origine", "")) in ("simule", "mock") else ""


def _sources_devis(devis):
    vues, out = set(), []
    for l in lire(devis, "lignes", []) or []:
        for s in lire(l, "sources", []) or []:
            cle = lire(s, "code")
            if cle not in vues:
                vues.add(cle)
                out.append({"code": cle, "libelle": lire(s, "libelle"), "reference": lire(s, "reference")})
    return out


def _rendre_graphe(r, outil):
    if not r["trouve"]:
        return ReponseAgent("no_source", SANS_SOURCE, outil, [], r)
    return ReponseAgent("answered", r["reponse"], outil, r["sources"], r)


def _rendre_prix(r, outil):
    if r["statut"] == "infos_manquantes":
        txt = "Je ne peux pas chiffrer ce pré-devis. Informations manquantes : " + " ; ".join(r["bloquants"]) + "."
        if r["lignes_exclues"]:
            txt += " Lignes non chiffrables : " + " ; ".join(r["lignes_exclues"]) + "."
        return ReponseAgent("needs_info", txt, outil, [], r)
    d = r["devis"]
    txt = (f"Pré-devis pour {lire(d, 'client')} : total HT {_eur(lire(d, 'total_ht'))}, "
           f"TVA {_eur(lire(d, 'total_tva'))}, total TTC {_eur(lire(d, 'total_ttc'))}. "
           "À valider par Bruno avant tout envoi.")
    for titre, cle in (("Lignes exclues", "lignes_exclues"), ("À confirmer", "a_confirmer")):
        if r[cle]:
            txt += f" {titre} : " + " ; ".join(r[cle]) + "."
    avert = list(lire(d, "avertissements", []) or [])
    if avert:
        txt += " Avertissements : " + " ; ".join(avert)
    return ReponseAgent("answered", txt.strip() + _simule(d), outil, _sources_devis(d), r)


def _rendre_kpis(k, outil):
    txt = (f"Période {lire(k, 'periode')} : {lire(k, 'devis_en_cours')} devis en cours "
           f"({_eur(lire(k, 'montant_en_cours_ht'))} HT), taux de transformation "
           f"{_pct(lire(k, 'taux_transformation_pct'))}, chiffre d'affaires signé "
           f"{_eur(lire(k, 'ca_signe_ht'))} HT sur {lire(k, 'nb_devis')} devis.")
    return ReponseAgent("answered", txt + _simule(k), outil, [], k)


MAX_RELANCES_CITEES = 3


def _jour(v):
    return v.strftime("%d/%m") if hasattr(v, "strftime") else str(v)[8:10] + "/" + str(v)[5:7]


def _rendre_alertes(a, outil):
    alertes = list(lire(a, "alertes", []) or [])
    if not alertes:
        return ReponseAgent("answered", "Aucune alerte en cours." + _simule(a), outil, [], a)
    critiques = [x for x in alertes if lire(x, "niveau") == "critique"]
    relances = [x for x in alertes if lire(x, "type") == "devis_sans_reponse"]
    autres = [x for x in alertes if x not in relances]
    txt = f"{len(alertes)} alerte(s) dont {len(critiques)} critique(s)."
    if autres:
        txt += " " + " ".join(f"[{lire(x, 'niveau')}] {lire(x, 'message')}" for x in autres)
    if relances:
        plus_anciens = ", ".join(
            f"{lire(x, 'objet')} ({_jour(lire(x, 'echeance'))})" for x in relances[:MAX_RELANCES_CITEES])
        txt += (f" {len(relances)} devis sans réponse depuis plus de 10 jours, les plus anciens : {plus_anciens}.")
    # Sources des seules alertes citées dans la réponse (le détail complet reste dans `donnees`).
    citees = autres + relances[:MAX_RELANCES_CITEES]
    vues, sources = set(), []
    for x in citees:
        src = lire(x, "source")
        code = lire(src, "code") if src else None
        if src and code not in vues:
            vues.add(code)
            sources.append({"code": code, "libelle": lire(src, "libelle"), "reference": lire(src, "reference")})
    return ReponseAgent("answered", txt + _simule(a), outil, sources, a)


RENDUS = {"search_graph": _rendre_graphe, "calculate_price": _rendre_prix,
          "get_kpis": _rendre_kpis, "get_alerts": _rendre_alertes}


# ------------------------------------------------------------------ orchestrateur
class Orchestrateur:
    def __init__(self, selecteur, outils=None):
        self.selecteur = selecteur
        self.outils = outils if outils is not None else outils_par_defaut()

    def _arguments(self, nom, message, args_llm):
        """Arguments réellement transmis : le message de l'utilisateur est copié par le code."""
        if nom == "search_graph":
            return {"question": message}
        if nom == "calculate_price":
            return {"note": message}
        if nom == "get_kpis":
            p = str(args_llm.get("periode") or "").strip()
            return {"periode": p} if _PERIODE.fullmatch(p) else {}
        return {}

    def repondre(self, message):
        if not isinstance(message, str) or not message.strip():
            return ReponseAgent("refused", "Message vide.", code="EMPTY_MESSAGE")
        message = message.strip()
        if len(message) < MIN_MESSAGE:  # même seuil que AskRequest (P4) : inutile d'appeler le LLM
            return ReponseAgent("refused", "Message trop court.", code="MESSAGE_TOO_SHORT")
        if len(message) > MAX_MESSAGE:
            return ReponseAgent("refused", f"Message trop long ({MAX_MESSAGE} caractères maximum).",
                                code="MESSAGE_TOO_LONG")
        try:
            brut = self.selecteur.choisir(message, self.outils)
        except LLMError as e:
            log.warning("Sélection d'outil impossible : %s", e)
            return ReponseAgent("error", INDISPONIBLE, code="LLM_UNAVAILABLE")

        nom, args_llm = _choix(brut)
        if nom == "aucun":
            return ReponseAgent("refused", HORS_PERIMETRE, code="NO_TOOL")
        if nom not in self.outils:
            # Réponse illisible ou outil inventé : repli sûr sur la recherche sourcée, qui refuse sans source.
            log.info("Choix d'outil invalide (%r) : repli sur search_graph", nom)
            nom = "search_graph"
        outil = self.outils[nom]
        try:
            resultat = outil.executer(self._arguments(nom, message, args_llm))
        except ArgumentsInvalides as e:
            return ReponseAgent("refused", f"Demande incomplète : {e}.", nom, code="INVALID_ARGUMENTS")
        except OutilError as e:
            return ReponseAgent("error", str(e), nom, code="TOOL_ERROR")
        except Exception as e:  # noqa: BLE001 - le détail interne (clés, URL) ne doit jamais remonter
            from .extraction import ExtractionError

            if isinstance(e, ExtractionError):  # messages contrôlés, sûrs à afficher
                return ReponseAgent("error", str(e), nom, code=e.code)
            log.warning("Outil %s en échec : %s", nom, type(e).__name__)
            return ReponseAgent("error", ECHEC_OUTIL, nom, code="TOOL_FAILED")
        return RENDUS[nom](resultat, nom)


def get_orchestrateur(simule=False):
    """Orchestrateur de production : routeur Groq + services réels de P4 (pricing, tableau, alerts).
    simule=True : prix, KPI et alertes simulés (essais sans données)."""
    return Orchestrateur(SelecteurOutil(), outils_par_defaut() if simule else outils_reels())
