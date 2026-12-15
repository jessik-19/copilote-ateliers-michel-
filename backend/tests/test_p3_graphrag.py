"""Tests P3 GraphRAG.
- Tests hors ligne : faux client Neo4j et faux LLM (toujours exécutés).
- Tests live : exécutés seulement si NEO4J_URI et NEO4J_PASSWORD sont définis
  (et MISTRAL_API_KEY / LLM_API_KEY pour le test de bout en bout).
"""
import json
import os

import pytest

from app.ia import graphrag as g
from app.ia import neo4j_https as nh
from app.ia.llm import LLMError, MistralLLM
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
    assert len(g.Neo4jSearch(FakeClient(rows)).search("millet")) == g.MAX_PASSAGES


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
    for k in ("MISTRAL_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(LLMError):
        MistralLLM().answer("q", [])


# ---------- live (base P2 réelle) ----------
LIVE = bool(os.getenv("NEO4J_URI") and os.getenv("NEO4J_PASSWORD"))
LIVE_LLM = LIVE and bool(os.getenv("MISTRAL_API_KEY") or os.getenv("LLM_API_KEY"))
skip_live = pytest.mark.skipif(not LIVE, reason="NEO4J_URI / NEO4J_PASSWORD absents")


@skip_live
def test_live_connexion():
    assert Neo4jHTTPS.from_env().run("RETURN 1 AS n") == [{"n": 1}]


@skip_live
def test_live_cypher_provenance_complete():
    rows = Neo4jHTTPS.from_env().run(g.CYPHER)
    assert rows, "Graphe vide : exécuter graph/load_graph.py"
    for r in rows:
        assert r["fichier"] and r["onglet"] and r["ligne"] is not None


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


@pytest.mark.skipif(not LIVE_LLM, reason="clé Mistral absente")
def test_live_bout_en_bout():
    e = g.get_engine()
    r = e.repondre("Quel est l'accord de Millet ?")
    assert r.trouve and r.sources
    r = e.repondre("Quelle est la couleur du bureau de Bruno ?")
    assert r.trouve is False and r.reponse == g.REFUS
