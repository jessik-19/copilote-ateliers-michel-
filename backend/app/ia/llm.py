"""Agent GraphRAG : répond à partir des passages du graphe. Prompt : prompts/graphrag.txt."""
from .agent import Agent, LLMError  # noqa: F401  (LLMError réexporté pour les imports existants)


class GroqLLM(Agent):
    prompt_name = "graphrag"

    def answer(self, question, passages):
        contexte = "\n".join(f"[{i}] {p.contenu} (source : {p.reference})"
                             for i, p in enumerate(passages, 1))
        return self.chat(f"Question : {question}\nPassages :\n{contexte}")
