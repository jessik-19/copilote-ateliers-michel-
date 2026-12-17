"""Outils de l'agent P3-03 : search_graph, calculate_price, get_kpis, get_alerts.

Un outil = un nom, une description, des paramètres déclarés et une fonction Python.
Le LLM ne fait que CHOISIR un outil ; c'est le code qui valide les arguments et exécute.

`outils_reels()` branche les services de P4 (pricing.chiffrer, tableau.get_kpis, alerts.lister).
`outils_par_defaut()` utilise des adaptateurs SIMULÉS (origine = "simule") pour les tests hors ligne :
    outils_par_defaut(prix=fonction, kpis=fonction, alertes=fonction)
Chaque fonction injectée reçoit les mêmes arguments que l'adaptateur simulé et renvoie un dict
(ou un modèle Pydantic de app/schemas.py : les deux sont acceptés).
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable


class OutilError(RuntimeError):
    """Erreur contrôlée d'un outil : message sûr, sans secret ni détail interne."""


class ArgumentsInvalides(ValueError):
    pass


@dataclass(frozen=True)
class Param:
    nom: str
    type: type
    description: str
    obligatoire: bool = True


@dataclass(frozen=True)
class Outil:
    nom: str
    description: str
    fonction: Callable
    params: tuple = field(default_factory=tuple)

    def valider(self, arguments):
        """Garde uniquement les paramètres déclarés, vérifie type et présence. Sinon ArgumentsInvalides."""
        arguments = arguments if isinstance(arguments, dict) else {}
        propres = {}
        for p in self.params:
            v = arguments.get(p.nom)
            if v is None or v == "":
                if p.obligatoire:
                    raise ArgumentsInvalides(f"paramètre manquant : {p.nom}")
                continue
            if p.type is str:
                if not isinstance(v, str):
                    raise ArgumentsInvalides(f"{p.nom} doit être un texte")
                propres[p.nom] = v.strip()
            elif p.type is int:
                if isinstance(v, bool) or not isinstance(v, (int, str)) or not str(v).strip().lstrip("-").isdigit():
                    raise ArgumentsInvalides(f"{p.nom} doit être un entier")
                propres[p.nom] = int(v)
            else:  # pragma: no cover - types non prévus
                raise ArgumentsInvalides(f"type non géré pour {p.nom}")
        return propres

    def executer(self, arguments):
        return self.fonction(**self.valider(arguments))

    def resume(self):
        """Ligne de description injectée dans le prompt de sélection."""
        if not self.params:
            return f"- {self.nom}() : {self.description}"
        args = ", ".join(f"{p.nom}{'' if p.obligatoire else '?'}" for p in self.params)
        return f"- {self.nom}({args}) : {self.description}"


def lire(obj, cle, defaut=None):
    """Lit un champ dans un dict ou un modèle (Pydantic ou autre) de façon uniforme."""
    if isinstance(obj, dict):
        return obj.get(cle, defaut)
    return getattr(obj, cle, defaut)


# ------------------------------------------------------------------ adaptateurs simulés (V1)
def kpis_simules(periode=None):
    return {"devis_en_cours": 12, "montant_en_cours_ht": Decimal("48200.00"),
            "taux_transformation_pct": Decimal("41.5"), "ca_signe_ht": Decimal("186400.00"),
            "nb_devis": 95, "periode": periode or "2026", "origine": "simule"}


def alertes_simulees():
    return {"date_reference": "2026-12-17", "origine": "simule", "alertes": [
        {"type": "accord_expire", "niveau": "critique", "objet": "Millet Portes & Fenêtres",
         "message": "L'accord-cadre Millet Portes & Fenêtres a expiré le 30/06/2026 (remise 0 %).",
         "echeance": "2026-06-30",
         "source": {"code": "ACC-Millet Portes & Fenêtres", "libelle": "Accord fournisseur Millet",
                    "reference": "2-Referentiels-Ateliers-Michel.xlsx | Accords_Fournisseurs | ligne 6"}},
    ]}


def prix_simule(requete):
    """Faux calcul, volontairement grossier et marqué `simule` : ne sert qu'aux tests d'orchestration."""
    lignes, total = [], Decimal("0")
    for l in requete["lignes"]:
        ht = Decimal("1000.00") * l["quantite"]
        total += ht
        lignes.append({"ref_produit": l["ref_produit"], "quantite": l["quantite"], "total_ht": ht})
    tva = (total * Decimal("0.10")).quantize(Decimal("0.01"))
    return {"statut": "a_valider", "envoi_autorise": False, "client": requete["chantier"]["client"],
            "lignes": lignes, "total_ht": total, "total_tva": tva, "total_ttc": total + tva,
            "avertissements": ["Calcul SIMULÉ (V1) : ne pas utiliser pour un client."],
            "hypotheses": [], "origine": "simule"}


# ------------------------------------------------------------------ vrais services de P4 / P1
def outils_reels(aujourd_hui=None, **kw):
    """Registre branché sur les services de P4 (app/services : pricing, tableau, alerts).

    Les imports sont faits à l'appel : ce module reste importable sans pandas ni base. Les erreurs des
    services sont converties en OutilError (message sûr). `aujourd_hui` sert aux tests ; sinon la date du jour.
    """
    from datetime import date

    def jour():
        return aujourd_hui or date.today()

    def prix(requete):
        from app import schemas
        from app.services import pricing, referentiel
        try:
            demande = schemas.QuotePreviewRequest(**requete)
        except Exception:  # noqa: BLE001 - validation Pydantic : le détail reste interne
            raise OutilError("Pré-devis invalide : vérifier le client, le logement et les produits.") from None
        try:
            return pricing.chiffrer(demande, jour())
        except pricing.ProduitInconnu as e:
            raise OutilError(str(e)) from None
        except referentiel.ReferentielError:
            raise OutilError("Le référentiel des prix est indisponible.") from None

    def kpis(periode=None):
        from app.services import activite, tableau
        try:
            return tableau.get_kpis(periode)
        except activite.DonneesIndisponibles:
            raise OutilError("Les données des devis sont indisponibles.") from None

    def alertes():
        from app.services import activite, alerts, referentiel
        try:
            return alerts.lister(jour())
        except (activite.DonneesIndisponibles, referentiel.ReferentielError):
            raise OutilError("Les données des alertes sont indisponibles.") from None

    return outils_par_defaut(prix=prix, kpis=kpis, alertes=alertes, **kw)


# ------------------------------------------------------------------ construction des outils
def _outil_search_graph(moteur):
    def search_graph(question):
        m = moteur() if callable(moteur) else moteur
        r = m.repondre(question)
        return {"trouve": bool(lire(r, "trouve")), "reponse": lire(r, "reponse") or "",
                "sources": [{"code": lire(s, "code"), "libelle": lire(s, "libelle"),
                             "reference": lire(s, "reference")} for s in lire(r, "sources", [])]}
    return Outil("search_graph",
                 "Règles TVA / RGE, majorations de pose, accords fournisseurs, produits, devis, "
                 "factures et chantiers du référentiel. Répond avec sources ou refuse.",
                 search_graph, (Param("question", str, "question en français"),))


def _outil_calcul_prix(extraire, vers_requete, prix):
    def calculate_price(note):
        fiche = extraire(note)
        preview = vers_requete(fiche)
        if not preview["pret"]:
            return {"statut": "infos_manquantes", "bloquants": preview["bloquants"],
                    "a_confirmer": preview["a_confirmer"], "lignes_exclues": preview["lignes_exclues"],
                    "devis": None}
        devis = prix(preview["requete"])
        return {"statut": "calcule", "bloquants": [], "a_confirmer": preview["a_confirmer"],
                "lignes_exclues": preview["lignes_exclues"], "devis": devis}
    return Outil("calculate_price",
                 "Pré-devis chiffré (prix HT, TVA, TTC) à partir d'une note de chantier décrivant "
                 "client, logement et produits. Calcul déterministe, jamais fait par le LLM.",
                 calculate_price, (Param("note", str, "texte de la demande"),))


def _outil_kpis(kpis):
    def get_kpis(periode=None):
        return kpis(periode)
    return Outil("get_kpis",
                 "Indicateurs commerciaux : devis en cours, montant en cours, taux de transformation, CA signé.",
                 get_kpis, (Param("periode", str, "année, par exemple 2026", obligatoire=False),))


def _outil_alertes(alertes):
    def get_alerts():
        return alertes()
    return Outil("get_alerts",
                 "Alertes en cours : accords fournisseurs expirés ou proches de l'échéance, devis sans réponse.",
                 get_alerts)


def outils_par_defaut(moteur=None, extraire=None, vers_requete=None, prix=None, kpis=None, alertes=None):
    """Registre {nom: Outil}. Ce qui n'est pas fourni est simulé (prix, kpis, alertes) ou chargé à la demande
    (graphe et extraction : importés seulement à l'appel, pour que les tests n'aient besoin ni de Neo4j ni de clé).
    """
    if moteur is None:
        def moteur():
            from .graphrag import get_engine
            return get_engine()
    if extraire is None:
        def extraire(note):
            from .extraction import extract_chantier_note
            return extract_chantier_note(note)
    if vers_requete is None:
        def vers_requete(fiche):
            from .extraction import to_quote_request
            return to_quote_request(fiche)
    prix = prix or prix_simule
    kpis = kpis or kpis_simules
    alertes = alertes or alertes_simulees
    liste = (_outil_search_graph(moteur), _outil_calcul_prix(extraire, vers_requete, prix),
             _outil_kpis(kpis), _outil_alertes(alertes))
    return {o.nom: o for o in liste}
