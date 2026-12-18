"""Tests de la classe mère Agent, du chargement des prompts et de GroqLLM (hors ligne)."""
import json
from pathlib import Path

import pytest

from app.ia import agent as agent_mod
from app.ia.agent import Agent, LLMError
from app.ia.llm import GroqLLM
from app.ia.prompts import load_prompt


class FakeResp:
    def __init__(self, texte="ok"):
        self.texte = texte

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps({"choices": [{"message": {"content": self.texte}}]}).encode()


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    for k in ("LLM_BASE_URL", "GROQ_MODEL", "LLM_MODEL", "LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def capture(monkeypatch):
    vu = {}

    def fake(req, timeout=None):
        vu["body"] = json.loads(req.data.decode("utf-8"))
        vu["url"] = req.full_url
        return FakeResp(" Réponse [1] ")

    monkeypatch.setattr(agent_mod, "urlopen", fake)
    return vu


def test_prompt_charge_depuis_fichier():
    p = load_prompt("graphrag")
    assert "INSUFFISANT" in p and "PROCÉDURE" in p


def test_prompt_inconnu_ou_invalide():
    with pytest.raises(FileNotFoundError):
        load_prompt("nexiste_pas")
    for nom in ("../agent", "", "a/b", "A B"):
        with pytest.raises(ValueError):
            load_prompt(nom)


def test_prompt_plus_dans_le_code_python():
    source = (Path(agent_mod.__file__).parent / "llm.py").read_text(encoding="utf-8")
    assert "INSUFFISANT" not in source and "Tu réponds" not in source


def test_temperature_zero_et_prompt_envoyes(env, capture):
    sortie = GroqLLM().answer("Q ?", [])
    assert sortie == "Réponse [1]"
    body = capture["body"]
    assert body["temperature"] == 0
    assert body["messages"][0] == {"role": "system", "content": load_prompt("graphrag")}
    assert body["messages"][1]["content"].startswith("Question : Q ?")
    assert capture["url"].endswith("/chat/completions")


def test_groqllm_herite_de_agent_sans_redefinir_chat():
    assert issubclass(GroqLLM, Agent)
    assert "chat" not in GroqLLM.__dict__ and "__init__" not in GroqLLM.__dict__


def test_nouvel_agent_reutilise_la_classe_mere(env, capture):
    class AgentTest(Agent):
        prompt_name = "graphrag"

        def run(self, texte):
            return self.chat(texte)

    assert AgentTest().run("bonjour") == "Réponse [1]"
    assert capture["body"]["messages"][1]["content"] == "bonjour"
    assert capture["body"]["temperature"] == 0


def test_prompt_name_non_defini(env):
    with pytest.raises(LLMError, match="prompt_name"):
        Agent().chat("x")


def test_fichier_prompt_absent_devient_llmerror(env):
    class AgentSansPrompt(Agent):
        prompt_name = "nexiste_pas"

    with pytest.raises(LLMError, match="Prompt introuvable"):
        AgentSansPrompt().chat("x")


def test_modele_et_url_par_env(env, capture, monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("LLM_BASE_URL", "https://exemple.test/v1/")
    GroqLLM().answer("Q ?", [])
    assert capture["body"]["model"] == "openai/gpt-oss-120b"
    assert capture["url"] == "https://exemple.test/v1/chat/completions"


# ---------- limite de débit (429) : nouvelle tentative
def _agent_429(monkeypatch, reponses):
    import io
    import json
    from urllib.error import HTTPError

    from app.ia import agent as mod

    attentes, appels = [], []
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(mod, "_attendre", attentes.append)

    class Rep:
        def __init__(self, texte):
            self.texte = texte

        def __enter__(self):
            return io.BytesIO(json.dumps({"choices": [{"message": {"content": self.texte}}]}).encode())

        def __exit__(self, *a):
            return False

    def faux(req, timeout=None):
        appels.append(1)
        r = reponses.pop(0)
        if isinstance(r, int):
            msg = '{"error":{"message":"Rate limit. Please try again in 5.8125s."}}'
            raise HTTPError("u", r, "x", {}, io.BytesIO(msg.encode()))
        return Rep(r)

    monkeypatch.setattr(mod, "urlopen", faux)
    return mod, attentes, appels


def test_429_puis_succes(monkeypatch):
    mod, attentes, appels = _agent_429(monkeypatch, [429, "ok"])
    from app.ia.llm import GroqLLM
    assert GroqLLM().chat("q") == "ok" and len(appels) == 2
    assert attentes == [pytest.approx(6.3125)]


def test_429_persistant_apres_deux_reprises(monkeypatch):
    mod, attentes, appels = _agent_429(monkeypatch, [429, 429, 429])
    from app.ia.llm import GroqLLM, LLMError
    with pytest.raises(LLMError, match="429"):
        GroqLLM().chat("q")
    assert len(appels) == 3 and len(attentes) == 2


def test_autre_erreur_http_sans_reprise(monkeypatch):
    mod, attentes, appels = _agent_429(monkeypatch, [401])
    from app.ia.llm import GroqLLM, LLMError
    with pytest.raises(LLMError, match="401"):
        GroqLLM().chat("q")
    assert len(appels) == 1 and attentes == []


def test_delai_429_plafonne():
    from app.ia.agent import _delai_429
    assert _delai_429("try again in 1m2.5s") == 30 and _delai_429("rien") == 10


def test_graine_groq_par_defaut_et_desactivable(monkeypatch):
    monkeypatch.delenv("LLM_SEED", raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    assert GroqLLM()._graine() == {"seed": 0}
    monkeypatch.setenv("LLM_SEED", "-")
    assert GroqLLM()._graine() == {}
    monkeypatch.setenv("LLM_BASE_URL", "https://autre.exemple/v1")
    monkeypatch.delenv("LLM_SEED")
    assert GroqLLM()._graine() == {}


def test_reponse_tronquee_par_max_tokens_est_une_erreur(monkeypatch):
    import io
    import json

    mod, _, _ = _agent_429(monkeypatch, ["ok"])

    class Rep:
        def __enter__(self):
            corps = {"choices": [{"message": {"content": "Le fournisseur Millet Portes"}, "finish_reason": "length"}]}
            return io.BytesIO(json.dumps(corps).encode())

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(mod, "urlopen", lambda req, timeout=None: Rep())
    from app.ia.llm import GroqLLM, LLMError
    with pytest.raises(LLMError, match="tronquée"):
        GroqLLM().chat("q")


def test_graphrag_laisse_assez_de_tokens_au_raisonnement():
    from app.ia.llm import GroqLLM
    assert GroqLLM.max_tokens >= 1200
