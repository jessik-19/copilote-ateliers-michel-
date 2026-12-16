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
