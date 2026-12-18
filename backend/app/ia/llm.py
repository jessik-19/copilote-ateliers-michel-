"""Agent GraphRAG : répond à partir des passages du graphe. Prompt : prompts/graphrag.txt."""
from .agent import Agent, LLMError  # noqa: F401  (LLMError réexporté pour les imports existants)


class GroqLLM(Agent):
    prompt_name = "graphrag"
    max_tokens = 1500  # gpt-oss compte son raisonnement dans max_tokens : 600 coupait les réponses longues (Q7, Q8)

    def answer(self, question, passages):
        contexte = "\n".join(f"[{i}] {p.contenu} (source : {p.reference})"
                             for i, p in enumerate(passages, 1))
        return self.chat(f"Question : {question}\nPassages :\n{contexte}")
