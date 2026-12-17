"""Classe mère des agents LLM (P3).

Elle porte tout ce qui est commun : configuration par variables d'environnement,
chargement du prompt, appel HTTP chat/completions, erreurs lisibles.
La température est fixée à 0 : l'agent suit sa procédure, sans créativité.

Un nouvel agent n'écrit que son prompt (app/ia/prompts/<nom>.txt) et sa méthode métier :

    class ExtractionAgent(Agent):
        prompt_name = "extraction_notes"

        def extract(self, note: str) -> str:
            return self.chat(f"Note : {note}")
"""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .prompts import load_prompt


class LLMError(RuntimeError):
    pass


class Agent:
    prompt_name = ""  # nom du fichier prompts/<prompt_name>.txt, à définir dans chaque agent
    temperature = 0  # procédural et reproductible
    max_tokens = 600
    default_base_url = "https://api.groq.com/openai/v1"
    default_model = "llama-3.3-70b-versatile"

    def __init__(self, timeout=30):
        self.base = (os.getenv("LLM_BASE_URL") or self.default_base_url).rstrip("/")
        self.key = os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY", "")
        self.model = os.getenv("GROQ_MODEL") or os.getenv("LLM_MODEL") or self.default_model
        self.timeout = timeout

    @property
    def system_prompt(self):
        if not self.prompt_name:
            raise LLMError(f"{type(self).__name__} : prompt_name non défini")
        try:
            return load_prompt(self.prompt_name)
        except (OSError, ValueError):
            raise LLMError(f"Prompt introuvable : {self.prompt_name}") from None

    def chat(self, user_content):
        """Envoie le prompt système de l'agent + le message utilisateur, renvoie le texte."""
        if not self.key:
            raise LLMError("GROQ_API_KEY (ou LLM_API_KEY) requis")
        data = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_content},
            ],
        }
        url = self.base if self.base.endswith("/chat/completions") else self.base + "/chat/completions"
        req = Request(url, data=json.dumps(data).encode("utf-8"),
                      headers={"Authorization": "Bearer " + self.key,
                               "Content-Type": "application/json",
                               # Groq (Cloudflare) peut rejeter l'User-Agent par défaut de urllib
                               "User-Agent": "copilote-michel-p3/1.0"},
                      method="POST")
        try:
            with urlopen(req, timeout=self.timeout) as r:
                content = json.load(r)["choices"][0]["message"]["content"]
        except HTTPError as e:
            try:
                detail = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                detail = ""
            raise LLMError(f"HTTP {e.code} sur {url} (modèle {self.model}) : {detail}") from None
        return (content if isinstance(content, str) else "").strip()
