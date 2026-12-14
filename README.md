# Copilote des Ateliers Michel

Application web qui aide Bruno, menuisier RGE près d'Angers, à piloter son atelier : réponses sourcées sur son référentiel (TVA, règles RGE, accords fournisseurs), tableau de bord de ses devis, pré-devis à partir de ses notes de chantier.

> Projet MD5 Data & IA × Mandelbrot, semaine du 14 décembre 2026. **Toutes les données sont fictives.**

- **URL de l'application** : _à compléter_
- **Vidéo de démo** : _à compléter_
- **Parcours de démo** : _à compléter (compte ou étapes)_

## Fonctionnalités

| Module | Statut |
| --- | --- |
| Question au référentiel (GraphRAG, réponse avec source) | à faire |
| Tableau de bord (devis en cours, taux de signature, CA prévu) | à faire |
| Pré-devis depuis les notes de chantier, validé par Bruno | à faire |
| Alertes (accord qui expire, devis sans réponse > 10 jours) | bonus |

## Architecture

```
Front (React + Vite, Vercel)
        │  HTTP / JSON
        ▼
API (FastAPI, Render) ──► PostgreSQL (Supabase) : devis, clients, chantiers, compta
        │            └──► Neo4j (AuraDB Free)  : produits, fournisseurs, règles RGE/TVA, accords
        └──► LLM appelé par API, avec des outils (requête graphe, calcul de prix)
```

Règle d'or : aucun prix ne part chez un client sans validation de Bruno dans l'interface.

## Arborescence

```
backend/    API FastAPI (routes, outils LLM, tests)
frontend/   Interface React
data/raw/   Données fictives brutes fournies (ne pas modifier)
data/clean/ Données nettoyées produites par les scripts
sql/        Schéma SQL et requêtes (tableau de bord, alertes)
graph/      Ontologie, chargement Neo4j, requêtes Cypher
scripts/    Nettoyage et chargement des données
docs/       Plan, décisions, preuves (chrono, 10 questions de test)
```

## Lancer le projet en local

```bash
cp .env.example .env          # puis remplir les clés (jamais committées)

# API
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload # http://localhost:8000/docs

# Front
cd frontend
npm install && npm run dev    # http://localhost:5173
```

## Équipe

| Rôle | Membre |
| --- | --- |
| Cheffe de projet, déploiement, alertes | Angie |
| Données et SQL | _à compléter_ |
| Graphe de connaissances | _à compléter_ |
| API et IA | _à compléter_ |
| Front | _à compléter_ |

Conventions de travail : voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Preuves

- Gain de temps chronométré : _à compléter_ (docs/preuves.md)
- 10 questions de Bruno, graphe vs tableur dans un prompt : _à compléter_ (docs/questions-test.md)
- Tests : `cd backend && pytest`

## Limites connues

_À compléter honnêtement avant vendredi._
