"""Tests P3 GraphRAG.
- Tests hors ligne : faux client Neo4j et faux LLM (toujours exécutés).
- Tests live : exécutés seulement si NEO4J_URI et NEO4J_PASSWORD sont définis
  (et GROQ_API_KEY / LLM_API_KEY pour le test de bout en bout).
  Le .env est chargé par tests/conftest.py.
"""
import json
import os

import pytest

from app.ia import graphrag as g
from app.ia import neo4j_https as nh
from app.ia.llm import GroqLLM, LLMError
from app.ia.neo4j_https import Neo4jHTTPS

ROWS = [
    {"code": "RGE-FEN-01", "libelle": "Fenêtres", "reference": "Art. 278-0 bis A CGI",
     "contenu": "Règle RGE-FEN-01 : Fenêtres; Uw max=1.3; Delta R min=non renseigné; "
                "TVA=5.5; majoration pose=non renseigné",
     "fichier": "2-Referentiels-Ateliers-Michel.xlsx", "onglet": "Regles_RGE_2026", "ligne": 2},
    {"code": "ACC-MILLET", "libelle": "Accord fournisseur Millet", "reference": None,
     "contenu": "Fournisseur Millet ; accord actif=False; remise %=8; fin=2026-06-30",
     "fichier": "2-Referentiels-Ateliers-Michel.xlsx", "onglet": "Accords_Fournisseurs", "ligne": 5},
]


class FakeClient:
    def __init__(self, rows=None, exc=None):
        self.rows, self.exc = rows or [], exc

    def run(self, statement, parameters=None):
        if self.exc:
            raise self.exc
        return self.rows


class FakeLLM:
    def __init__(self, text="Réponse [1]", exc=None):
        self.text, self.exc, self.calls = text, exc, 0

    def answer(self, question, passages):
        self.calls += 1
        if self.exc:
            raise self.exc
        return self.text


def engine(rows=ROWS, llm=None, exc=None):
    return g.GraphRAG(g.Neo4jSearch(FakeClient(rows, exc)), llm or FakeLLM())


# ---------- hors ligne ----------
def test_mots_filtre_stop_et_accents():
    assert "millet" in g._mots("Quel est l'accord de Millet ?")
    assert "quel" not in g._mots("Quel est l'accord de Millet ?")
    assert "fen" in g._mots("Quel taux TVA indique RGE-FEN-01 ?")


@pytest.mark.parametrize("q", ["", "   ", None, 42])
def test_question_vide_refus_sans_llm(q):
    llm = FakeLLM()
    r = engine(llm=llm).repondre(q)
    assert r.trouve is False and r.reponse == g.REFUS and r.sources == []
    assert llm.calls == 0


def test_reponse_sourcee():
    r = engine().repondre("Quel taux TVA indique RGE-FEN-01 ?")
    assert r.trouve is True and r.origine == "graphrag"
    assert r.sources and r.sources[0].code == "RGE-FEN-01"
    assert "Regles_RGE_2026 | ligne 2" in r.sources[0].reference
    assert "Art. 278-0 bis A CGI" in r.sources[0].reference


DEVIS_FACT = [
    {"code": "D2026-099", "libelle": "Devis D2026-099 (Mme Bertrand-Lemoine)", "reference": None,
     "contenu": "Devis D2026-099 ; client Mme Bertrand-Lemoine ; taux tva appliqué=5.5; "
                "attestation tva=non fournie; ",
     "fichier": "devis_Bertrand_3.pdf", "onglet": "devis", "ligne": 1},
    {"code": "FA5369", "libelle": "Facture FA5369 (MenuiZ'Ouest)", "reference": None,
     "contenu": "Facture fournisseur FA5369 ; fournisseur MenuiZ'Ouest ; montant ht=1548.72; "
                "remarques=voir avoir; ",
     "fichier": "scan_DOC_20260452.jpg", "onglet": "facture", "ligne": 1},
]


def test_devis_attestation_non_fournie_retrouve():
    r = engine(DEVIS_FACT).repondre("Le devis D2026-099 a-t-il une attestation TVA ?")
    assert r.trouve and r.sources[0].code == "D2026-099"
    assert "devis_Bertrand_3.pdf" in r.sources[0].reference


def test_facture_voir_avoir_retrouvee():
    r = engine(DEVIS_FACT).repondre("La facture FA5369 mentionne-t-elle un avoir ?")
    assert r.trouve and r.sources[0].code == "FA5369"


def test_cypher_couvre_devis_et_factures():
    assert ":Devis" in g.CYPHER and ":FactureFournisseur" in g.CYPHER
    assert ":A_RECU_DEVIS" in g.CYPHER and ":A_EMIS" in g.CYPHER and ":Chantier" in g.CYPHER


def test_pluriel_et_accords():
    assert g._mots("Où en sont nos accords-cadres fournisseurs et quelles remises ?") == \
        ["accord", "cadre", "fournisseur", "remise"]


def test_accords_pluriel_retrouve_les_accords():
    r = engine().repondre("Quels sont les accords fournisseurs ?")
    assert r.trouve and r.sources[0].code == "ACC-MILLET"


def test_accord_millet_retrouve():
    r = engine().repondre("Quel est l'accord de Millet ?")
    assert r.trouve and r.sources[0].code == "ACC-MILLET"


def test_sans_source_refus_sans_llm():
    llm = FakeLLM()
    r = engine(llm=llm).repondre("Quelle est la couleur du bureau de Bruno ?")
    assert r.trouve is False and r.reponse == g.REFUS and r.sources == []
    assert llm.calls == 0


def test_llm_insuffisant_refus():
    r = engine(llm=FakeLLM("INSUFFISANT")).repondre("accord Millet")
    assert r.trouve is False and r.sources == []


def test_llm_vide_refus():
    assert engine(llm=FakeLLM("")).repondre("accord Millet").trouve is False


@pytest.mark.parametrize("exc", [LLMError("x"), OSError("x"), ValueError("x"), KeyError("x")])
def test_panne_llm_controlee(exc):
    r = engine(llm=FakeLLM(exc=exc)).repondre("accord Millet")
    assert r.trouve is False and r.reponse == g.INDISPONIBLE and r.sources == []


def test_panne_neo4j_controlee_sans_fuite():
    r = engine(exc=nh.Neo4jError("secret-password")).repondre("accord Millet")
    assert r.reponse == g.INDISPONIBLE and "secret" not in r.reponse


def test_max_passages():
    rows = [dict(ROWS[1], code=f"A{i}") for i in range(12)]
    assert len(g.Neo4jSearch(FakeClient(rows)).search("millet")) == g.MAX_PAR_TYPE


def _passages(n):
    return [g.Passage(f"C{i}", "l", "r", "c") for i in range(1, n + 1)]


@pytest.mark.parametrize("texte,attendu", [
    ("ok [1]", ["C1"]),
    ("ok 【2】", ["C2"]),
    ("ok [1, 3]", ["C1", "C3"]),
    ("ok [1] et [3]", ["C1", "C3"]),
    ("sans citation", ["C1", "C2", "C3"]),
    ("hors plage [9]", ["C1", "C2", "C3"]),
])
def test_cites(texte, attendu):
    assert [p.code for p in g._cites(texte, _passages(3))] == attendu


def _accords():
    return [dict(ROWS[1], code="ACC-Millet", libelle="Accord fournisseur Millet")] + [
        dict(ROWS[1], code=f"ACC-{n}", libelle=f"Accord fournisseur {n}",
             contenu=f"Fournisseur {n} ; accord actif=True") for n in ("K-Line", "Somfy", "Deceuninck")]


def test_sources_limitees_aux_passages_cites():
    rows = _accords()
    rows[0]["contenu"] = "Fournisseur Millet ; accord actif=False"
    r = engine(rows, FakeLLM("Millet est inactif [1]")).repondre("Quel est l'accord de Millet ?")
    assert [s.code for s in r.sources] == ["ACC-Millet"]


def test_mot_generique_ne_noie_pas_le_resultat():
    rows = _accords()
    rows[0]["contenu"] = "Fournisseur Millet ; accord actif=False"
    ps = g.Neo4jSearch(FakeClient(rows)).search("accord Millet")
    assert [p.code for p in ps] == ["ACC-Millet"]


def test_question_generale_garde_plusieurs_fiches():
    rows = [dict(ROWS[1], code=f"ACC-{n}", libelle=f"Accord fournisseur {n}")
            for n in ("A", "B", "C")]
    assert len(g.Neo4jSearch(FakeClient(rows)).search("accords fournisseur")) == 3


def test_code_exact_prioritaire():
    ps = g.Neo4jSearch(FakeClient(ROWS)).search("Quel taux TVA indique RGE-FEN-01 ?")
    assert ps[0].code == "RGE-FEN-01"


def test_neo4j_url_et_unwrap(monkeypatch):
    c = Neo4jHTTPS("neo4j+s://abc123.databases.neo4j.io", "neo4j", "pw", "neo4j")
    assert c.url == "https://abc123.databases.neo4j.io:443/db/neo4j/query/v2"
    assert c.headers["Authorization"].startswith("Basic ")

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self):
            return json.dumps({"data": {"fields": ["a", "b"],
                "values": [[{"$type": "Integer", "_value": "1"}, "x"]]}}).encode()

    monkeypatch.setattr(nh, "urlopen", lambda req, timeout=None: Resp())
    assert c.run("RETURN 1") == [{"a": "1", "b": "x"}]


def test_neo4j_erreur_api(monkeypatch):
    c = Neo4jHTTPS("abc.databases.neo4j.io", "u", "p")

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"errors": [{"code": "X"}]}).encode()

    monkeypatch.setattr(nh, "urlopen", lambda req, timeout=None: Resp())
    with pytest.raises(nh.Neo4jError):
        c.run("RETURN 1")


def test_llm_sans_cle(monkeypatch):
    for k in ("GROQ_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(LLMError):
        GroqLLM().answer("q", [])


def test_llm_http_error_lisible(monkeypatch):
    import io
    from urllib.error import HTTPError
    from app.ia import agent as llm_mod

    def boom(req, timeout=None):
        raise HTTPError("u", 401, "x", {}, io.BytesIO(b'{"error":"invalid key"}'))

    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(llm_mod, "urlopen", boom)
    with pytest.raises(LLMError, match="401"):
        GroqLLM().answer("q", [])


# ---------- live (base P2 réelle) ----------
LIVE = bool(os.getenv("NEO4J_URI") and os.getenv("NEO4J_PASSWORD"))
LIVE_LLM = LIVE and bool(os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY"))
skip_live = pytest.mark.skipif(not LIVE, reason="NEO4J_URI / NEO4J_PASSWORD absents")


@skip_live
def test_live_connexion():
    assert Neo4jHTTPS.from_env().run("RETURN 1 AS n") == [{"n": 1}]


@skip_live
def test_live_cypher_provenance_complete():
    rows = Neo4jHTTPS.from_env().run(g.CYPHER)
    assert rows, "Graphe vide : exécuter graph/load_graph.py"
    for r in rows:
        assert r["fichier"]  # onglet/ligne absents sur Devis et FactureFournisseur (PDF/scans)


@skip_live
def test_live_recherche_millet():
    ps = g.Neo4jSearch(Neo4jHTTPS.from_env()).search("Quel est l'accord de Millet ?")
    assert any("millet" in p.contenu.lower() for p in ps)


@skip_live
def test_live_recherche_regle_rge():
    ps = g.Neo4jSearch(Neo4jHTTPS.from_env()).search("Quel taux TVA indique RGE-FEN-01 ?")
    assert any(p.code == "RGE-FEN-01" for p in ps)


@skip_live
def test_live_hors_perimetre():
    assert g.Neo4jSearch(Neo4jHTTPS.from_env()).search(
        "Quelle est la couleur du bureau de Bruno ?") == []


@pytest.mark.skipif(not LIVE_LLM, reason="clé Groq absente")
def test_live_bout_en_bout():
    e = g.get_engine()
    r = e.repondre("Quel est l'accord de Millet ?")
    assert r.trouve and r.sources
    r = e.repondre("Quelle est la couleur du bureau de Bruno ?")
    assert r.trouve is False and r.reponse == g.REFUS


def test_facture_sans_onglet_ni_ligne_et_doublons():
    row = {"code": "F-1123", "libelle": "Facture F-1123 (MenuiZ'Ouest)", "reference": None,
           "contenu": "Facture fournisseur F-1123 ; fournisseur MenuiZ'Ouest ; prix unitaire ht=1548.72; "
                      "anomalie=Écart de prix unitaire BAIE ALU 240; ",
           "fichier": "F-1123.pdf", "onglet": None, "ligne": None}
    r = engine([row, dict(row)]).repondre("Quel prix MenuiZ'Ouest pour la baie alu 240 (F-1123) ?")
    assert r.trouve and len(r.sources) == 1
    assert r.sources[0].reference == "F-1123.pdf"


@pytest.mark.parametrize("texte,attendu_texte,attendu_codes", [
    ("Prix A [3] et prix B [4].", "Prix A [1] et prix B [2].", ["C3", "C4"]),
    ("Réponse [2, 4].", "Réponse [1, 2].", ["C2", "C4"]),
    ("Règle 【3】 puis [1].", "Règle 【2】 puis [1].", ["C1", "C3"]),
    ("Réponse [1].", "Réponse [1].", ["C1"]),
    ("sans citation", "sans citation", ["C1", "C2", "C3", "C4"]),
    ("hors plage [9]", "hors plage [9]", ["C1", "C2", "C3", "C4"]),
])
def test_renumerotation_suit_les_sources_affichees(texte, attendu_texte, attendu_codes):
    t, cites = g._renumeroter(texte, _passages(4))
    assert t == attendu_texte and [p.code for p in cites] == attendu_codes


def test_reponse_renumerotee_de_bout_en_bout():
    rows = [dict(ROWS[1], code=f"F{i}", libelle=f"Facture F{i} menuiz ouest baie alu") for i in range(1, 4)]
    r = engine(rows, FakeLLM("1548 € [2] puis 1502 € [3]")).repondre("prix menuiz ouest baie alu")
    assert r.reponse == "1548 € [1] puis 1502 € [2]" and len(r.sources) == 2


def test_prompt_conditions_dates_et_ecart_de_prix():
    from app.ia.prompts import load_prompt

    p = load_prompt("graphrag")
    assert "conditions écrites dans le passage" in p and "dates de début et de fin" in p
    assert "écart de prix à vérifier" in p


def test_limite_cypher_couvre_les_devis_csv():
    # Régression : 100 devis (devis.csv) saturaient « LIMIT 100 » et coupaient factures et chantiers.
    assert f"LIMIT {g.MAX_LIGNES}" in g.CYPHER and g.MAX_LIGNES >= 1000


def test_avertissement_si_requete_tronquee(caplog):
    rows = [dict(ROWS[1], code=f"A{i}") for i in range(g.MAX_LIGNES)]
    with caplog.at_level("WARNING"):
        g.Neo4jSearch(FakeClient(rows)).search("millet")
    assert "limite atteinte" in caplog.text


def test_cypher_regle_expose_toutes_les_proprietes():
    # Q1 : les conditions (attestation, ancienneté du logement...) doivent arriver au LLM, pas seulement Uw et le taux.
    bloc = g.CYPHER.split("UNION ALL")[0]
    assert "keys(r)" in bloc and "source_" in bloc and "seuil_uw_max" in bloc
