# Copilote des Ateliers Michel

Application web qui aide Bruno, menuisier RGE près d'Angers, à piloter son atelier : tableau de bord de ses devis, réponses sourcées sur son référentiel (TVA, règles RGE, accords fournisseurs), pré-devis à partir de ses notes de chantier, alertes et brief du matin.

> Projet MD5 Data & IA × Mandelbrot, semaine du 14 décembre 2026. **Toutes les données sont fictives.**

- **URL de l'application** : _à compléter_
- **Vidéo de démo (~10 min)** : _à compléter_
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

| Module | Périmètre testable | Statut |
| --- | --- | --- |
| Tableau de bord | 3 à 4 KPI SQL fiables (devis en cours, montant, taux de transformation, CA prévu par mois), filtres simples | à faire |
| Question au référentiel (GraphRAG) | Réponses TVA/RGE/fournisseurs avec la règle et la source citées ; refus si aucune source | à faire |
| Pré-devis | Bruno colle sa note de chantier → le LLM la structure → prix calculé par le code à partir du graphe → **validation humaine obligatoire** | à faire |
| Alertes | Accord fournisseur qui expire, devis sans réponse depuis 10 jours ; affichées dans l'application | à faire |
| Brief du matin | Synthèse à la demande : devis en attente, alertes, chantiers de la semaine | à faire |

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

### Contrats d'API

| Méthode | Route | Rôle |
| --- | --- | --- |
| GET | `/health` | Vérifie que l'API est en ligne |
| GET | `/kpis` | Indicateurs du tableau de bord |
| POST | `/ask` | Question en langage naturel → réponse + sources (graphe) |
| POST | `/quotes/preview` | Note de chantier ou formulaire → pré-devis chiffré (brouillon) |
| GET | `/alerts` | Alertes en cours |
| GET | `/morning-brief` | Brief du matin |

Les réponses ont des champs d'erreur stables ; les prix et les sources ne sont jamais inventés. Documentation interactive : `/docs` (OpenAPI).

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
docs/       Preuves : chrono, 10 questions, matrice de tests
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

Conventions de travail (branches, commits, pull requests) : voir [CONTRIBUTING.md](CONTRIBUTING.md).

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

- **Gain de temps chronométré** : un devis fait à la main (référence 75 min) contre le même avec le copilote : _à compléter_ (`docs/preuves.md`)
- **10 questions de Bruno** : réponses du copilote (graphe) comparées à un LLM avec le tableur collé dans le prompt : _à compléter_ (`docs/questions-test.md`)
- **Matrice de tests** (T01 à T14 : KPI, questions, question inconnue, pré-devis, validation humaine, alertes, brief, erreurs API/LLM, déploiement, secrets, parcours E2E) : _à compléter_
- Tests automatisés : `cd backend && pytest`

## Limites connues

_À compléter honnêtement avant la livraison (ex. périmètre du référentiel, qualité de l'OCR des factures, dépendance au LLM gratuit)._
