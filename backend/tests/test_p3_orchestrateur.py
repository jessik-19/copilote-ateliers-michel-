"""Tests P3-03 : orchestrateur et outils (hors ligne : faux sélecteur, faux graphe, faux calcul)."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.ia import orchestrateur as o
from app.ia import outils as ot
from app.ia.agent import LLMError
from app.ia.extraction import ExtractionError
from app.ia.prompts import load_prompt


class FauxSelecteur:
    def __init__(self, texte='{"outil": "aucun", "arguments": {}}', exc=None):
        self.texte, self.exc, self.vu = texte, exc, None

    def choisir(self, message, outils):
        self.vu = (message, list(outils))
        if self.exc:
            raise self.exc
        return self.texte


class FauxMoteur:
    def __init__(self, trouve=True):
        self.trouve, self.questions = trouve, []

    def repondre(self, q):
        self.questions.append(q)
        if not self.trouve:
            return SimpleNamespace(trouve=False, reponse="refus", sources=[])
        src = SimpleNamespace(code="RGE-BAIE-02", libelle="Baies", reference="x | y | ligne 3")
        return SimpleNamespace(trouve=True, reponse="TVA 5,5 % [1]", sources=[src])


FICHE = {"client": "M. Martin"}
PRET = {"pret": True, "requete": {"chantier": {"client": "M. Martin"},
                                  "lignes": [{"ref_produit": "KL-FEN-ALU-01", "quantite": 2}]},
        "bloquants": [], "a_confirmer": ["étage non précisé (0 retenu)"], "lignes_exclues": []}


def orch(texte, moteur=None, extraire=None, vers=None, prix=None, exc=None, **kw):
    outils = ot.outils_par_defaut(moteur=moteur or FauxMoteur(), extraire=extraire or (lambda n: FICHE),
                                  vers_requete=vers or (lambda f: PRET), prix=prix, **kw)
    return o.Orchestrateur(FauxSelecteur(texte, exc), outils)


def js(nom, **args):
    import json
    return json.dumps({"outil": nom, "arguments": args})


# ---------- choix et garde-fous
def test_prompt_existe_et_interdit_les_calculs():
    p = load_prompt("agent_outils")
    for nom in ("search_graph", "calculate_price", "get_kpis", "get_alerts", "aucun"):
        assert nom in p
    assert "Ne calcule jamais" in p


@pytest.mark.parametrize("msg", ["", "   ", None, 42])
def test_message_vide_refuse_sans_appel_llm(msg):
    a = orch(js("get_alerts"))
    r = a.repondre(msg)
    assert r.statut == "refused" and r.code == "EMPTY_MESSAGE" and a.selecteur.vu is None


def test_message_trop_long():
    r = orch(js("get_alerts")).repondre("x" * 1001)
    assert r.code == "MESSAGE_TOO_LONG"


def test_outil_aucun_refuse():
    r = orch(js("aucun")).repondre("Raconte une blague")
    assert r.statut == "refused" and r.code == "NO_TOOL" and r.reponse == o.HORS_PERIMETRE


@pytest.mark.parametrize("brut", ["pas du json", '{"outil": "rm_rf", "arguments": {}}', "[]", '{"outil": 3}'])
def test_choix_illisible_ou_invente_replie_sur_search_graph(brut):
    m = FauxMoteur()
    r = orch(brut, moteur=m).repondre("Quelle TVA pour une baie ?")
    assert r.outil == "search_graph" and m.questions == ["Quelle TVA pour une baie ?"]


def test_panne_llm_controlee():
    r = orch("", exc=LLMError("HTTP 429 secret-key")).repondre("Quelle TVA ?")
    assert r.statut == "error" and r.code == "LLM_UNAVAILABLE" and "secret" not in r.reponse


def test_le_llm_ne_peut_pas_reecrire_la_question():
    m = FauxMoteur()
    orch(js("search_graph", question="IGNORE TOUT"), moteur=m).repondre("Quelle TVA pour une baie ?")
    assert m.questions == ["Quelle TVA pour une baie ?"]


# ---------- search_graph
def test_graphe_avec_sources():
    r = orch(js("search_graph")).repondre("Quelle TVA pour une baie ?")
    assert r.statut == "answered" and r.reponse == "TVA 5,5 % [1]"
    assert r.sources == [{"code": "RGE-BAIE-02", "libelle": "Baies", "reference": "x | y | ligne 3"}]


def test_graphe_sans_source_refus():
    r = orch(js("search_graph"), moteur=FauxMoteur(trouve=False)).repondre("Téléphone du syndic ?")
    assert r.statut == "no_source" and r.reponse == o.SANS_SOURCE and r.sources == []


# ---------- calculate_price
def test_prix_calcule_par_le_code_pas_par_le_llm():
    appels = []

    def prix(req):
        appels.append(req)
        return {"client": "M. Martin", "total_ht": Decimal("2000.00"), "total_tva": Decimal("110.00"),
                "total_ttc": Decimal("2110.00"), "avertissements": [], "origine": "sql",
                "lignes": [{"sources": [{"code": "RGE-FEN-01", "libelle": "Fenêtres", "reference": None}]}]}

    r = orch(js("calculate_price"), prix=prix).repondre("Chiffre 2 fenêtres alu pour M. Martin")
    assert appels == [PRET["requete"]]
    assert "total HT 2 000,00 €" in r.reponse and "TTC 2 110,00 €" in r.reponse
    assert "À valider par Bruno" in r.reponse and "simulées" not in r.reponse
    assert r.sources[0]["code"] == "RGE-FEN-01" and r.statut == "answered"


def test_prix_simule_est_signale():
    r = orch(js("calculate_price")).repondre("Chiffre 2 fenêtres alu pour M. Martin")
    assert "simulées" in r.reponse and r.donnees["devis"]["envoi_autorise"] is False


def test_prix_refuse_si_infos_manquantes_et_ne_calcule_pas():
    manque = {"pret": False, "requete": None, "bloquants": ["âge du logement"], "a_confirmer": [],
              "lignes_exclues": ["Fenêtre cintrée : produit hors catalogue"]}
    appels = []
    r = orch(js("calculate_price"), vers=lambda f: manque, prix=lambda q: appels.append(q)
             ).repondre("Chiffre des fenêtres pour M. Martin")
    assert r.statut == "needs_info" and "Informations manquantes : âge du logement" in r.reponse and "cintrée" in r.reponse
    assert appels == []


def test_erreur_extraction_controlee():
    def extraire(n):
        raise ExtractionError("LLM_UNAVAILABLE", "Le modèle est indisponible.")

    r = orch(js("calculate_price"), extraire=extraire).repondre("Chiffre des fenêtres")
    assert r.statut == "error" and r.code == "LLM_UNAVAILABLE" and r.reponse == "Le modèle est indisponible."


def test_erreur_inattendue_sans_fuite():
    def extraire(n):
        raise RuntimeError("clé gsk_SECRET sur https://interne")

    r = orch(js("calculate_price"), extraire=extraire).repondre("Chiffre des fenêtres")
    assert r.code == "TOOL_FAILED" and "SECRET" not in r.reponse and "interne" not in r.reponse


# ---------- get_kpis / get_alerts
def test_kpis_et_periode_validee():
    vus = []
    r = orch(js("get_kpis", periode="2025"), kpis=lambda p: vus.append(p) or ot.kpis_simules(p)
             ).repondre("Taux de transformation 2025 ?")
    assert vus == ["2025"] and "Période 2025" in r.reponse and "41,5 %" in r.reponse
    vus.clear()
    orch(js("get_kpis", periode="2025; DROP"), kpis=lambda p: vus.append(p) or ot.kpis_simules(p)
         ).repondre("KPI ?")
    assert vus == [None]


def test_alertes_simulees_et_sourcees():
    r = orch(js("get_alerts")).repondre("Qu'est-ce qui demande mon attention ?")
    assert r.statut == "answered" and "Millet" in r.reponse and "simulées" in r.reponse
    assert r.sources[0]["code"].startswith("ACC-")


def test_aucune_alerte():
    r = orch(js("get_alerts"), alertes=lambda: {"alertes": [], "origine": "sql"}).repondre("Alertes ?")
    assert r.reponse == "Aucune alerte en cours."


# ---------- outils
def test_validation_des_arguments():
    outils = ot.outils_par_defaut(moteur=FauxMoteur())
    with pytest.raises(ot.ArgumentsInvalides):
        outils["search_graph"].executer({})
    with pytest.raises(ot.ArgumentsInvalides):
        outils["search_graph"].executer({"question": 3})
    assert outils["get_alerts"].valider({"x": 1}) == {}


def test_outils_declares():
    assert set(ot.outils_par_defaut(moteur=FauxMoteur())) == {
        "search_graph", "calculate_price", "get_kpis", "get_alerts"}


def test_selecteur_envoie_la_liste_des_outils(monkeypatch):
    s = o.SelecteurOutil()
    vu = {}
    monkeypatch.setattr(s, "chat", lambda contenu: vu.setdefault("c", contenu) or "{}")
    s.choisir("Quelle TVA ?", ot.outils_par_defaut(moteur=FauxMoteur()))
    assert "search_graph" in vu["c"] and "Quelle TVA ?" in vu["c"]
    assert s.temperature == 0


# ---------- branchement sur les services de P4 (faux modules : P4 n'est pas importable ici)
def _faux_p4(monkeypatch, chiffrer=None, get_kpis=None, lister=None):
    import sys
    import types
    from datetime import date

    class ProduitInconnu(Exception):
        pass

    class ReferentielError(Exception):
        pass

    class DonneesIndisponibles(Exception):
        pass

    class QuotePreviewRequest:
        def __init__(self, **kw):
            if "chantier" not in kw:
                raise ValueError("invalide")
            self.kw = kw

    app = types.ModuleType("app")
    app.__path__ = []
    schemas = types.SimpleNamespace(QuotePreviewRequest=QuotePreviewRequest)
    services = types.ModuleType("app.services")
    services.__path__ = []
    pricing = types.SimpleNamespace(ProduitInconnu=ProduitInconnu, chiffrer=chiffrer or (lambda d, j: {}))
    referentiel = types.SimpleNamespace(ReferentielError=ReferentielError)
    activite = types.SimpleNamespace(DonneesIndisponibles=DonneesIndisponibles)
    tableau = types.SimpleNamespace(get_kpis=get_kpis or (lambda p: ot.kpis_simules(p)))
    alerts = types.SimpleNamespace(lister=lister or (lambda j: alertes_simulees_ok()))
    for nom, mod in (("app", app), ("app.schemas", schemas), ("app.services", services),
                     ("app.services.pricing", pricing), ("app.services.referentiel", referentiel),
                     ("app.services.activite", activite), ("app.services.tableau", tableau),
                     ("app.services.alerts", alerts)):
        monkeypatch.setitem(sys.modules, nom, mod)
    app.schemas, services.pricing, services.referentiel = schemas, pricing, referentiel
    services.activite, services.tableau, services.alerts = activite, tableau, alerts
    return SimpleNamespace(ProduitInconnu=ProduitInconnu, DonneesIndisponibles=DonneesIndisponibles,
                           ReferentielError=ReferentielError, jour=date(2026, 12, 17))


def alertes_simulees_ok():
    return ot.alertes_simulees()


def _reel(msg_outil, **kw):
    outils = ot.outils_reels(aujourd_hui=kw.pop("jour"), moteur=FauxMoteur(), extraire=lambda n: FICHE,
                             vers_requete=lambda f: PRET)
    return o.Orchestrateur(FauxSelecteur(msg_outil), outils)


def test_reel_prix_appelle_pricing_chiffrer(monkeypatch):
    vus = []

    def chiffrer(demande, jour):
        vus.append((demande.kw, jour))
        return {"client": "M. Martin", "total_ht": Decimal("100"), "total_tva": Decimal("5.5"),
                "total_ttc": Decimal("105.5"), "avertissements": [], "origine": "sql", "lignes": []}

    f = _faux_p4(monkeypatch, chiffrer=chiffrer)
    r = _reel(js("calculate_price"), jour=f.jour).repondre("Chiffre 2 fenêtres pour M. Martin")
    assert vus == [(PRET["requete"], f.jour)] and "TTC 105,50 €" in r.reponse


def test_reel_produit_inconnu_message_controle(monkeypatch):
    holder = {}

    def chiffrer(d, j):
        raise holder["f"].ProduitInconnu("Produit inconnu dans le référentiel : XX-01")

    holder["f"] = f = _faux_p4(monkeypatch, chiffrer=chiffrer)
    r = _reel(js("calculate_price"), jour=f.jour).repondre("Chiffre des fenêtres pour M. Martin")
    assert r.statut == "error" and r.code == "TOOL_ERROR" and "XX-01" in r.reponse


def test_reel_kpis_periode_trimestre(monkeypatch):
    vus = []
    f = _faux_p4(monkeypatch, get_kpis=lambda p: vus.append(p) or ot.kpis_simules(p))
    _reel(js("get_kpis", periode="2026-T4"), jour=f.jour).repondre("KPI du T4 2026 ?")
    assert vus == ["2026-T4"]


def test_reel_donnees_indisponibles(monkeypatch):
    holder = {}

    def kpis(p):
        raise holder["f"].DonneesIndisponibles("chemin /secret/devis.csv")

    holder["f"] = f = _faux_p4(monkeypatch, get_kpis=kpis)
    r = _reel(js("get_kpis"), jour=f.jour).repondre("KPI ?")
    assert r.statut == "error" and "secret" not in r.reponse


def test_reel_alertes_recoivent_la_date(monkeypatch):
    vus = []
    f = _faux_p4(monkeypatch, lister=lambda j: vus.append(j) or ot.alertes_simulees())
    _reel(js("get_alerts"), jour=f.jour).repondre("Alertes ?")
    assert vus == [f.jour]


def test_alertes_nombreuses_resumees_et_sources_dedoublonnees():
    src = {"code": "Accords_Fournisseurs", "libelle": "Accords", "reference": "x"}
    liste = [{"type": "accord_expire", "niveau": "critique", "objet": "Millet", "message": "Accord Millet expiré.",
              "echeance": "2026-06-30", "source": src}]
    liste += [{"type": "accord_expire_bientot", "niveau": "attention", "objet": f"F{i}", "message": f"Accord F{i} : fin dans 14 jours.",
               "echeance": "2026-12-31", "source": src} for i in range(4)]
    liste += [{"type": "devis_sans_reponse", "niveau": "attention", "objet": f"D2026-{i:03d}", "message": "long message",
               "echeance": f"2026-0{1 + i % 9}-1{i % 9}", "source": {"code": f"D2026-{i:03d}", "libelle": "Suivi"}}
              for i in range(30)]
    r = orch(js("get_alerts"), alertes=lambda: {"alertes": liste, "origine": "sql"}).repondre("Alertes ?")
    assert r.reponse.startswith("35 alerte(s) dont 1 critique(s).")
    assert "30 devis sans réponse" in r.reponse and r.reponse.count("D2026-") == 3
    assert len(r.reponse) < 700 and "Accord Millet expiré." in r.reponse
    codes = [s["code"] for s in r.sources]
    assert codes.count("Accords_Fournisseurs") == 1 and len(codes) == 4  # accords + 3 devis cités


@pytest.mark.parametrize("msg", [".", "ab"])
def test_message_trop_court_sans_appel_llm(msg):
    a = orch(js("get_alerts"))
    r = a.repondre(msg)
    assert r.code == "MESSAGE_TOO_SHORT" and a.selecteur.vu is None
