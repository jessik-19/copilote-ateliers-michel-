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
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .prompts import load_prompt


class LLMError(RuntimeError):
    pass


ATTENTE_MAX_S = 30  # on n'attend jamais plus longtemps qu'une limite de débit annoncée


def _attendre(secondes):
    time.sleep(secondes)  # isolé pour que les tests n'attendent pas


def _delai_429(detail):
    """Secondes à attendre d'après « Please try again in 5.8s » (ou « 1m2.3s »), 10 s sinon, 30 s au plus."""
    m = re.search(r"try again in (?:(\d+)m)?(\d+(?:\.\d+)?)s", detail or "")
    delai = (int(m.group(1) or 0) * 60 + float(m.group(2)) + 0.5) if m else 10
    return min(delai, ATTENTE_MAX_S)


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

    def _graine(self):
        """`seed` rend les réponses reproductibles quand le fournisseur le gère (Groq). LLM_SEED=- le désactive."""
        valeur = os.getenv("LLM_SEED", "0" if "groq" in self.base else "")
        return {"seed": int(valeur)} if valeur.lstrip("-").isdigit() and valeur != "-" else {}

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
            **self._graine(),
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
        retries = max(0, int(os.getenv("LLM_MAX_RETRIES", "2") or 0))  # limite de débit (429) seulement
        for essai in range(retries + 1):
            try:
                with urlopen(req, timeout=self.timeout) as r:
                    choix = json.load(r)["choices"][0]
                content = choix["message"]["content"]
                if choix.get("finish_reason") == "length":
                    # Le modèle de raisonnement consomme max_tokens avant la fin de la réponse : texte coupé.
                    raise LLMError(f"Réponse tronquée (max_tokens={self.max_tokens}) : augmenter max_tokens")
                break
            except HTTPError as e:
                try:
                    detail = e.read().decode("utf-8", "replace")[:300]
                except Exception:
                    detail = ""
                if e.code == 429 and essai < retries:
                    _attendre(_delai_429(detail))
                    continue
                raise LLMError(f"HTTP {e.code} sur {url} (modèle {self.model}) : {detail}") from None
        return (content if isinstance(content, str) else "").strip()
