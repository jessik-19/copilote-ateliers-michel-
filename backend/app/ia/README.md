# IA du copilote (P3) : GraphRAG

Module qui répond aux questions de Bruno à partir du graphe Neo4j de P2, avec la source de chaque information. Il est appelé par l'API de P4 (`POST /ask`) ; il ne modifie aucun fichier de P2 ni de P4.

- **Responsable** : Fride Audrey Mobou (P3 IA)
- **Dépend de** : le graphe Neo4j chargé par P2 (`graph/load_graph.py`), le contrat `AskResponse` de P4 (`app/schemas.py`)
- **Tâches** : issues GitHub avec le label `P3 IA`

## Ce que fait le module

```
question ─► recherche dans le graphe (Cypher fixe, Neo4j en HTTPS 443)
         ─► passages retenus (règles RGE/TVA, accords, produits)
         ─► LLM (Groq) : répond uniquement à partir des passages
         ─► AskResponse : réponse + sources citées
```

Règles qui ne bougent pas :
- Une réponse sans source renvoie `trouve: false` : rien n'est inventé. Dans ce cas le LLM n'est pas appelé.
- Chaque source est tracée jusqu'à `fichier | onglet | ligne` (et la référence réglementaire pour les règles).
- Les sources renvoyées sont celles que le LLM cite (`[n]`) ; sans citation valide, tous les passages retenus.
- Le LLM ne calcule aucun prix : le calcul reste dans `app/services/pricing.py` (P4).
- En cas de panne Neo4j ou LLM, le front reçoit un message générique ; aucun secret ni détail interne n'est exposé (le détail va dans les logs).
- Aucune clé dans le code : tout passe par les variables d'environnement.

## Fichiers

| Fichier | Rôle |
| --- | --- |
| `neo4j_https.py` | Client Neo4j via la Query API HTTPS (port 443), sans Bolt ni paquet `neo4j` |
| `agent.py` | Classe mère `Agent` : configuration par env, chargement du prompt, appel chat/completions, erreurs lisibles, `temperature=0` |
| `llm.py` | `GroqLLM(Agent)` : agent GraphRAG, ne contient que sa méthode `answer` |
| `extraction.py` | P3-02 : `extract_chantier_note(note)` (note libre -> fiche structurée), validation par le code, `to_quote_request(fiche)` vers le contrat `/quotes/preview` |
| `prompts/` | Prompts des agents en fichiers `.txt` (`graphrag.txt`, `extraction_notes.txt`), chargés par `load_prompt(nom)` |
| `graphrag.py` | Requête Cypher fixe, recherche lexicale pondérée, appel du LLM, construction de `AskResponse` ; point d'entrée `get_engine().repondre(question)` |
| `../../scripts/check_graphrag_live.py` | Vérification manuelle sur la vraie base |
| `../../tests/test_p3_graphrag.py` | Tests hors ligne et tests live |

Schéma du graphe utilisé (défini par P2) : `RegleRGE_TVA`, `ProduitCatalogue`, `Fournisseur`, `AccordCadre`, relations `A_NEGOCIE` et `FOURNI_PAR`, propriétés de provenance `source_fichier`, `source_onglet`, `source_ligne`.

## Ajouter un agent

Créer `prompts/<nom>.txt` (prompt procédural, en étapes numérotées), puis :

```python
from .agent import Agent

class ExtractionAgent(Agent):
    prompt_name = "<nom>"

    def extract(self, note: str) -> str:
        return self.chat(f"Note : {note}")
```

La configuration, l'appel HTTP, la gestion d'erreurs et `temperature=0` viennent de la classe mère.

## Configuration

À mettre dans `.env` en local et dans Render en ligne. Ne jamais pousser ces valeurs sur GitHub.

| Variable | Rôle |
| --- | --- |
| `NEO4J_URI` | URI Aura (`neo4j+s://xxx.databases.neo4j.io`), convertie en `https://xxx.databases.neo4j.io:443` |
| `NEO4J_USERNAME` ou `NEO4J_USER` | Utilisateur (défaut `neo4j`) |
| `NEO4J_PASSWORD` | Mot de passe |
| `NEO4J_DATABASE` | Base (défaut `neo4j`) |
| `GROQ_API_KEY` ou `LLM_API_KEY` | Clé du LLM |
| `GROQ_MODEL` ou `LLM_MODEL` | Modèle (défaut `llama-3.3-70b-versatile`) ; testé avec `openai/gpt-oss-120b` |
| `LLM_BASE_URL` | Optionnel (défaut `https://api.groq.com/openai/v1`) ; autre fournisseur compatible OpenAI possible |

Les variables `GROQ_*` sont prioritaires sur `LLM_*`. Si un modèle est refusé (404 `model_not_found`), lister ceux de la clé sur `GET {LLM_BASE_URL}/models`.

## Brancher sur /ask

`app/services/assistant.py` (fichier de P4, à relire par Sandrine) :
- `repondre(question)` appelle le GraphRAG quand `GRAPHRAG_ACTIF=1`, sinon garde le comportement provisoire de P4 (les tests de P4 restent verts sans clé).
- `extraire_note(note)` renvoie `{"fiche": ..., "preview": ...}` (P3-02). Pas encore de route : à brancher par P4.

`GRAPHRAG_ACTIF=1` se met dans Render, pas dans le `.env` local utilisé par `pytest` (sinon les tests de P4 appelleraient le graphe et le LLM).

## Tester

Depuis `backend/` (PowerShell) :

```powershell
python -m pytest -q                                   # tests P4 + tests P3 hors ligne
python scripts/check_graphrag_live.py --no-llm        # Neo4j seul
python scripts/check_graphrag_live.py                 # Neo4j + LLM
python scripts/check_graphrag_live.py -q "Votre question ?"
python scripts/run_p3.py questions --fichier questions.txt --out ../docs/questions-test.md   # les 10 questions
python scripts/run_p3.py notes                         # alias de check_extraction_live.py
python scripts/check_extraction_live.py               # P3-02 : les 4 notes vs vérité de terrain
python scripts/check_extraction_live.py --fichier "C:\chemin\memo.txt"   # un mémo, n'importe où
python scripts/check_extraction_live.py --interactif  # mémos saisis un par un
```

- Les tests hors ligne utilisent un faux Neo4j et un faux LLM.
- Les 6 tests live ne s'exécutent que si `NEO4J_URI` et `NEO4J_PASSWORD` (et `GROQ_API_KEY` pour le test de bout en bout) sont définis ; le `.env` est lu automatiquement.
- Le graphe doit être chargé avant le test réel : `python graph/load_graph.py` (P2).

Questions de contrôle :
- `Quel est l'accord de Millet ?` : réponse sourcée sur `Accords_Fournisseurs`
- `Quel taux TVA indique RGE-FEN-01 ?` : réponse sourcée sur `Regles_RGE_2026`
- `Quelle est la couleur du bureau de Bruno ?` : refus (`trouve: false`)

## Avancement

| Tâche | État |
| --- | --- |
| P3-01 GraphRAG : questions au référentiel | Fonctionne sur la base P2 réelle (42 fiches citables, 0 sans provenance) ; à brancher dans `assistant.py` après revue |
| Passage des 10 questions de Bruno (avec P2) | À faire |
| P3-02 Extraction des notes de chantier | Code et tests hors ligne écrits ; à vérifier en live sur les 4 notes (`scripts/check_extraction_live.py`) et à valider par Ange Muriel |
| P3-03 Agent : appels d'outils | À faire |
| P3-04 Brief du matin reformulé par LLM | À faire |

## Limites connues

- La recherche est lexicale (mots de la question retrouvés dans les fiches), pas sémantique : une question formulée avec des mots absents du référentiel peut ne rien retrouver et être refusée.
- La requête parcourt au plus 100 fiches : adapté à ce petit référentiel, à remplacer par des requêtes indexées si le volume grandit.
- Aucune relation `S_APPLIQUE_A` n'est exploitée : le module ne déduit pas qu'une règle s'applique à un chantier précis ; il restitue ce que contiennent les fiches.
- Les citations portent sur les fiches récupérées ; elles ne prouvent pas que chaque phrase générée est exacte. Relecture humaine nécessaire sur les cas sensibles (TVA, RGE).
- Le LLM est un service externe : disponibilité et quotas dépendent du palier gratuit du fournisseur. Les modèles gratuits changent sans préavis.
- Valeur à confirmer avec P2 : la remise de l'accord Millet ressort à 0 %.
