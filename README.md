# Copilote des Ateliers Michel

Application web qui aide Bruno, menuisier RGE près d'Angers, à piloter son atelier : tableau de bord de ses devis, réponses sourcées sur son référentiel (TVA, règles RGE, accords fournisseurs), pré-devis à partir de ses notes de chantier, alertes et brief du matin.

> Projet MD5 Data & IA × Mandelbrot, semaine du 14 décembre 2026. **Toutes les données sont fictives.**

- **Application** : https://copilote-ateliers-michel-frontend.vercel.app
- **API** : https://copilote-michel-api.onrender.com (documentation : [/docs](https://copilote-michel-api.onrender.com/docs)). Offre gratuite : le premier appel peut prendre jusqu'à une minute.
- **Vidéo de démo (~10 min)** : [regarder sur YouTube]([https://youtu.be/Vfw-nohTurQ](https://youtu.be/sWd6xIIetSk))
- **Parcours de démo** : Tableau de bord → Question au référentiel → Pré-devis → Alertes → Brief du matin

## Équipe

| Pôle | Membre | Responsabilité principale | Second rôle |
| --- | --- | --- | --- |
| P1 Data | Ange Muriel Kamguem Mande (cheffe de projet) | PostgreSQL, nettoyage des données de Bruno, KPI, règles de calcul | Valide les montants du pré-devis et les alertes ; chronomètre le gain de temps |
| P2 Graphe | Thanael Barthelemy| Neo4j, ontologie, script de chargement, sources, requêtes Cypher | Fournit les règles métier au pré-devis et au GraphRAG |
| P3 IA | Fride Audrey Mobou | GraphRAG, agent (LLM qui appelle des outils), extraction des notes de chantier, brief du matin | Teste les 10 questions et les cas sans source |
| P4 Backend | Sandrine Yao | FastAPI, endpoints, pré-devis, alertes, déploiement | Intégration et tests API |
| P5 Front / QA | Destiné Behanzin | React : dashboard, chat, formulaires ; tests E2E | Recette, README et vidéo |

Chaque pull request est relue par une personne d'un autre pôle.

## Fonctionnalités et définition de « terminé »

| Module | Ce que fait l'application | Statut |
| --- | --- | --- |
| Tableau de bord | 4 indicateurs (devis en cours, montant en cours, taux de transformation, CA signé), filtres par année, trimestre, mois et client, chiffre d'affaires par mois | Fait |
| Question au référentiel (GraphRAG) | Réponses TVA, RGE et fournisseurs avec la source citée ; « information absente » si aucune source | Fait |
| Pré-devis | Formulaire ou note de chantier collée → fiche remplie par le LLM → prix calculé par le code → **validation par Bruno obligatoire** | Fait |
| Alertes | Accords fournisseurs expirés ou qui finissent bientôt, devis sans réponse depuis plus de 10 jours (montant et relances) ; affichées dans l'application seulement | Fait |
| Brief du matin | Synthèse à la demande : devis en attente, alertes, chantiers de la semaine choisie | Fait |

Règle d'or : aucun prix ne part chez un client sans validation de Bruno dans l'interface.

## Architecture

```
Front React (Vercel)
        │  HTTP / JSON
        ▼
API FastAPI (Render) ──► PostgreSQL (Supabase) : devis, clients, chantiers, compta
        │             └─► Neo4j (AuraDB Free)  : produits, fournisseurs, règles RGE/TVA, accords, sources
        └─► LLM appelé par API, avec des outils : requête graphe, calcul de prix, lecture des KPI
```

Sources utilisées par la version en ligne le 17/12 :

- **Indicateurs, alertes sur les devis** : PostgreSQL (Supabase). Si la base ne répond pas, l'API lit `data/clean/devis.csv` à la place : les chiffres sont les mêmes, et le champ `origine` (`sql` ou `csv`) dit lequel est utilisé.
- **Prix et règles du pré-devis** : le référentiel Excel (`data/raw/referentiels-ateliers-michel.xlsx`).
- **Questions et notes de chantier** : graphe Neo4j et LLM (GraphRAG).

### Contrats d'API

| Méthode | Route | Rôle |
| --- | --- | --- |
| GET | `/health` | Vérifie que l'API est en ligne |
| GET | `/kpis?periode=&client=` | Indicateurs du tableau de bord, filtrables par période (`2026`, `2026-T4`, `2026-11`) et par client |
| GET | `/kpis/monthly` | Montants signés et en attente, mois par mois |
| GET | `/clients` | Liste des clients |
| POST | `/ask` | Question en langage naturel → réponse + sources (graphe) |
| POST | `/notes/extract` | Note de chantier → fiche du chantier, prête pour le pré-devis |
| POST | `/quotes/preview` | Fiche du chantier → pré-devis chiffré, au statut « à valider » |
| GET | `/alerts` | Alertes en cours |
| GET | `/morning-brief?semaine=` | Brief du matin et chantiers de la semaine (`S49`) |

Toute erreur a la même forme : `{"error": {"code": "...", "message": "..."}}`. Les prix et les sources ne sont jamais inventés. Détail des contrats : [docs/api-contrats.md](docs/api-contrats.md). Documentation interactive : `/docs`.

## Données

Les données brutes fournies sont dans `data/raw/` (voir `data/README.md`) : suivi des devis en désordre, export compta en latin-1, factures scannées, vieux devis PDF, notes de chantier, référentiel (14 produits, 9 règles RGE/TVA, 5 accords). Les scripts de `scripts/` les nettoient vers `data/clean/` puis les chargent en base ; le graphe est chargé par un script versionné dans `graph/`.

## Arborescence

```
backend/    API FastAPI (routes, outils LLM, tests)
frontend/   Interface React
data/raw/   Données fictives brutes fournies (ne pas modifier)
data/clean/ Données nettoyées produites par les scripts
sql/        Schéma SQL et requêtes (tableau de bord, alertes)
graph/      Ontologie, chargement Neo4j, requêtes Cypher
scripts/    Nettoyage et chargement des données
docs/       Contrats d'API, maquette, recette et preuves
```

## Lancer le projet en local

```bash
cp .env.example .env          # puis remplir les clés (jamais committées)

# API
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload # http://localhost:8000/docs

# Front
cd frontend
npm install && npm run dev    # http://localhost:5173
```

L'API en ligne n'accepte que le site Vercel. Pour travailler sur le front en local, lancez aussi l'API en local et gardez `VITE_API_URL=http://localhost:8000`.

Tests automatiques :

```bash
cd backend && pytest     # API
cd frontend && npm test  # front, sans lancer l'API
```

Conventions de travail (branches, commits, pull requests) : voir [CONTRIBUTING.md](CONTRIBUTING.md).

### Variables d'environnement

À mettre dans `.env` (local) ou dans les réglages de Render et de Vercel (en ligne). Jamais dans Git.

| Variable | Rôle |
| --- | --- |
| `DATABASE_URL` | Base PostgreSQL (Supabase) |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` | Graphe Neo4j (AuraDB) |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | LLM (API compatible OpenAI) ; `GROQ_API_KEY` et `GROQ_MODEL` sont aussi acceptés |
| `GRAPHRAG_ACTIF` | `1` pour activer le GraphRAG et la lecture des notes de chantier |
| `ALLOWED_ORIGINS` | Sites autorisés à appeler l'API (URL Vercel en ligne) |
| `VITE_API_URL` | Adresse de l'API, lue par le front |

## Planning

| Jalon | Échéance |
| --- | --- |
| API `/health` publique, contrats figés, données et sources identifiées | Lundi 14 soir |
| KPI réels et questions sourcées via l'API | Mardi 15 midi |
| 5 parcours visibles sur une URL de test | Mardi 15 soir |
| Application complète déployée | Mercredi 16 midi |
| Zéro bug bloquant, gel des fonctionnalités, matrice de tests remplie | Mercredi 16 soir |
| Version candidate validée sur la production | Jeudi 17, 12 h |
| URL, dépôt et vidéo livrés | Jeudi 17 soir |
| Présentation | Vendredi 18 |

## Preuves

« Une affirmation sans preuve ne compte pas. »

- **Gain de temps** : pour la note Gaudin, 75 min à la main (référence du planning, non mesurée) contre 24 s d'attente de l'application avec le copilote (médiane de 5 passages sur le site en ligne). Le temps de relecture de Bruno avant de valider n'est pas mesuré, donc le gain n'est pas chiffré. Détail dans [docs/preuves.md](docs/preuves.md).
- **10 questions de Bruno** : [docs/questions-test_r.md](docs/questions-test_r.md). 9 réponses correctes et 1 partielle, avec une source juste à chaque fois ; la question sans réponse dans les données est refusée proprement. Un LLM qui reçoit seulement le tableur couvre environ 6 questions sur 10 : les devis, factures et notes n'y sont pas.
- **Tests automatiques** (18/12) : 264 tests de l'API réussis (6 ignorés, ils demandent Neo4j ou une clé LLM), 69 tests du front réussis

### Matrice de tests

Recette jouée le 17/12 sur la version en ligne, sur ordinateur et téléphone. Détail, chiffres et méthode : [docs/recette.md](docs/recette.md).

| Test | Ce qu'on vérifie | Statut |
| --- | --- | --- |
| T01 | Indicateurs égaux au calcul sur les données | ✅ |
| T02 | Filtres période et client cohérents | ✅ |
| T03 | Question TVA/RGE : bonne règle et source affichée | ✅ |
| T04 | Question inconnue : rien d'inventé, absence signalée | ✅ |
| T05 | 10 questions métier consignées et analysées | ✅ (une réponse partielle, notée en limite) |
| T06 | Pré-devis standard : totaux, TVA et arrondis justes | ✅ |
| T07 | Pré-devis incomplet : bloqué, aucun montant fabriqué | ✅ |
| T08 | Validation humaine : aucun envoi automatique | ✅ |
| T09 | Alertes conformes aux échéances et aux statuts | ✅ |
| T10 | Brief cohérent avec les indicateurs et les alertes | ✅ |
| T11 | Erreur API ou LLM : message clair, aucune page cassée | ✅ |
| T12 | Site et API accessibles depuis une autre machine | ✅ |
| T13 | Secrets absents de Git, entrées contrôlées, accès limité | ✅ |
| T14 | Parcours complet sans échec | ✅ |

Bilan : 14 tests conformes sur 14, aucun bug bloquant. Un défaut mineur : le texte du brief écrit les nombres au format anglais (« 44.8 % ») et les pluriels entre parenthèses (« alerte(s) ») ; correction proposée dans la PR #87.

## Limites connues

- **Référentiel en lecture seule** : les produits, règles et accords ne se modifient pas depuis le site. L'API est publique et sans connexion : n'importe qui pourrait changer les prix.
- **Pré-devis** : le calcul repose sur 5 hypothèses, renvoyées avec chaque pré-devis (par exemple : facteur solaire supposé conforme, majorations additionnées). Elles restent à confirmer par un professionnel.
- **Validation** : « Valider » reste à l'écran et permet d'imprimer. Rien n'est enregistré ni envoyé au client.
- **LLM gratuit** : les réponses aux questions et la lecture des notes dépendent d'un LLM gratuit (Groq). Il peut être lent, limité en nombre d'appels, et lire deux fois la même note un peu différemment. Le prix, lui, est toujours calculé par le code.
- **Modèle du LLM** : Groq a retiré le modèle prévu par défaut dans le code (`llama-3.3-70b-versatile`). La production utilise `openai/gpt-oss-120b`, réglé par la variable `GROQ_MODEL` : il faut la renseigner.
- **Lecture des notes** : elle échoue parfois avec le message « La réponse du modèle n'est pas un JSON ». Cliquer sur « Réessayer » suffit.
- **Réponses courtes** : le copilote donne parfois le bon chiffre sans ses conditions. Par exemple, la TVA à 5,5 % sans rappeler le seuil Uw ni l'attestation (question 1).
- **Brief du matin** : il est écrit par des règles fixes, pas par le LLM. Les semaines sont numérotées sans année : les dates affichées sont celles de l'année en cours.
- **Hébergement gratuit** : l'API s'endort sans visite ; le premier appel peut prendre jusqu'à une minute.
- **Données** : toutes fictives, sur l'année 2026 seulement.
