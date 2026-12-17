# API du copilote (P4 Backend)

L'API FastAPI est le seul point d'entrée de l'application : le front l'appelle, et elle seule
interroge PostgreSQL (P1), le graphe Neo4j (P2) et le LLM (P3).

- **Responsable** : DataFin (P4 Backend)
- **API en ligne** : https://copilote-michel-api.onrender.com
- **Documentation interactive** : https://copilote-michel-api.onrender.com/docs
- **Contrats détaillés et format d'erreur** : [../docs/api-contrats.md](../docs/api-contrats.md)
- **Mes tâches** : issues GitHub avec le label `P4 backend`

> L'API gratuite s'endort sans visite : la première requête peut prendre jusqu'à 1 minute.

## État des routes

À mettre à jour à chaque fusion.

| Route | Écran du front | État | Source actuelle | Qui branche la vraie source |
| --- | --- | --- | --- | --- |
| `GET /health` | — | Réel | — | — |
| `GET /kpis` | Tableau de bord | Réel (`origine: "sql"`, secours `"csv"`) | PostgreSQL (Supabase) | Fait (P1) |
| `POST /ask` | Chat | Provisoire (accords seulement) | Excel du référentiel | P3 + P2 : `services/assistant.py`, `repondre` |
| `POST /quotes/preview` | Formulaire de devis | Réel | Excel du référentiel | P2 : `services/referentiel.py` (Neo4j) |
| `GET /alerts` | Bandeau d'alertes | Réel | Excel (accords) + PostgreSQL (devis sans réponse) | Fait (P1) |
| `GET /morning-brief` | Résumé du matin | Réel (règles) | /kpis + /alerts | P3 peut reformuler par LLM |
| `POST /notes/extract` | Formulaire de devis (« Coller ma note ») | Réel si `GRAPHRAG_ACTIF=1` | Note → fiche (LLM, P3) | P3 : `app/ia/extraction.py` |

## Pour brancher votre partie (P1, P2, P3)

Vous ne modifiez **qu'un fichier de `app/services/`**, sans changer le nom ni le format renvoyé
par la fonction. Les routes et le front ne bougent pas.

| Pôle | Fichier | Fonction à remplacer | Elle doit renvoyer |
| --- | --- | --- | --- |
| P1 Data | `app/services/activite.py` | `get_kpis()` | un `KpisResponse` (voir `app/schemas.py`) |
| P1 Data | `app/services/activite.py` | `get_devis_sans_reponse(aujourd_hui)` | une liste de `{"numero", "client", "date_envoi"}` |
| P2 Graphe | `app/services/referentiel.py` | `get_produit`, `get_regle`, `get_accords`, `get_accord` | les mêmes objets `Produit`, `Regle`, `Accord` |
| P3 IA | `app/services/assistant.py` | `repondre(question)` | un `AskResponse`, avec `trouve: false` si aucune source |

Avant d'ouvrir votre PR : `pytest` doit rester vert. Ce sont ces tests qui prouvent que rien n'est cassé.

## Règles qui ne bougent pas

- Le **prix est calculé par le code** (`app/services/pricing.py`), jamais par le LLM.
- Un pré-devis a toujours `statut: "a_valider"` et `envoi_autorise: false` : seul Bruno valide.
- Une réponse sans source renvoie `trouve: false` : rien n'est inventé.
- Toute erreur a la forme `{"error": {"code": "...", "message": "..."}}`.
- Aucune clé dans le code : tout passe par les variables d'environnement (`.env` en local, Render en ligne).

## Organisation du code

```
backend/
├── app/
│   ├── main.py          point d'entrée : CORS, erreurs, /health, branchement des routes
│   ├── schemas.py       contrats JSON (Pydantic) de toutes les routes
│   ├── deps.py          date du jour (remplacée dans les tests)
│   ├── routers/         les routes : reçoivent, vérifient, appellent un service
│   └── services/        le travail : calcul, règles, accès aux sources
├── tests/               35 tests pytest
├── pytest.ini           réglages de pytest
└── requirements.txt     bibliothèques Python
```

## Lancer en local

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows ; sous Mac/Linux : source .venv/bin/activate
pip install -r requirements.txt
pytest                            # 35 passed
uvicorn app.main:app --reload     # http://localhost:8000/docs
```

## Déploiement

- Hébergé sur **Render** (offre gratuite, région Frankfurt), service `copilote-michel-api`.
- **Chaque fusion dans `main` est redéployée automatiquement** (Auto-Deploy), en 1 à 2 minutes.
  Vérifier ensuite la version affichée par `/health`.
- Réglages : Root Directory `backend`, Build `pip install -r requirements.txt`,
  Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Health Check Path `/health`.
- Variables à saisir dans Render (jamais dans Git) : `ALLOWED_ORIGINS`, `DATABASE_URL`,
  `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.

## Avancement

À mettre à jour à chaque tâche terminée.

| Issue | Tâche | Jour prévu | État |
| --- | --- | --- | --- |
| #1 | Contrats des 6 routes et format d'erreur | lun. | Fait (PR #5) |
| #2 | Tests obligatoires avant fusion (CI) | lun. | Fait (PR #5) |
| #3 | Déploiement sur Render | lun. | Fait : /health en ligne |
| — | Brancher /kpis sur PostgreSQL (avec P1) | mar. matin | À faire |
| — | Brancher /ask sur le GraphRAG (avec P3 et P2) | mar. matin | À faire |
| — | /quotes/preview sur Neo4j (avec P2 et P1) | mar. après-midi | À faire |
| — | /alerts : devis sans réponse (avec P1) | mar. après-midi | À faire |
| — | Intégration : CORS, secrets, déploiement | mer. matin | À faire |
| — | Tests API : erreurs, entrées, logs | mer. après-midi | Fait : 16 tests ajoutés, logs par requête |
| — | Recette de production | jeu. matin | À faire |
| — | Release taguée et vérifications finales | jeu. après-midi | À faire |

## Logs

Une ligne par requête dans les logs Render : méthode, chemin, statut et durée, par exemple
`GET /kpis 200 12 ms`. Les erreurs (4xx, 5xx) sont en niveau WARNING ou ERROR.
Les contrôles de santé de Render (`GET /health`, toutes les 5 secondes) sont en niveau DEBUG,
pour que les vraies requêtes restent lisibles.
Le contenu des requêtes et les variables d'environnement ne sont jamais écrits dans les logs.
Niveau réglable avec la variable `LOG_LEVEL` (défaut : `INFO`).

## Limites connues

- `/kpis` renvoie des chiffres factices tant que PostgreSQL n'est pas branché.
- `/ask` ne répond qu'aux questions sur les accords fournisseurs tant que le GraphRAG n'est pas branché.
- Le calcul du pré-devis repose sur 5 hypothèses, renvoyées dans le champ `hypotheses` de chaque réponse
  (par exemple : facteur solaire Sw supposé conforme, majorations additionnées). À faire confirmer par l'équipe CMO5 SIJM.
