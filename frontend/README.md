# Front

Interface React + Vite du copilote, déployée sur Vercel.

## Lancer en local

```bash
cd frontend
cp .env.example .env.local   # VITE_API_URL = URL de l'API
npm install
npm run dev                  # http://localhost:5173
```

Autres commandes : `npm run build` (dossier `dist/`), `npm run preview`, `npm run lint`.

## API

- L'URL vient de `VITE_API_URL` (en ligne : https://copilote-michel-api.onrender.com).
- Tous les appels passent par `src/api/client.js` : il lit le format d'erreur `{"error": {"code", "message"}}` et attend jusqu'à 90 s, car l'API gratuite sur Render peut mettre ~1 min à se réveiller.
- L'en-tête affiche l'état de `GET /health`.

## Écrans

| Route | Écran | Issue |
| --- | --- | --- |
| `/` | Tableau de bord : 4 indicateurs lus dans `GET /kpis` | #18 |
| `/question` | Question au référentiel : `POST /ask`, réponse avec ses sources | #18 |
| `/pre-devis` | Pré-devis (validation par Bruno) | #19 |
| `/alertes` | Alertes | #19 |
| `/brief` | Brief du matin | #19 |

### Comportement des écrans

- **Chargement et erreurs** : `src/components/RequestStates.jsx` affiche l'attente, puis un message clair avec un bouton « Réessayer » si l'appel échoue.
- **Écrans en lecture seule** : le hook `src/hooks/useApi.js` appelle une route GET et renvoie `status`, `data`, `error` et `reload`.
- **Tableau de bord** : un bandeau « Chiffres d'exemple » s'affiche tant que l'API renvoie `origine: "mock"`. Il disparaît avec les données SQL (`origine: "sql"`).
- **Question** : si l'API renvoie `trouve: false`, l'écran affiche « Information absente du référentiel ». Une question doit faire entre 3 et 500 caractères.
- **Filtres du tableau de bord** : pas encore disponibles, `GET /kpis` n'accepte aucun paramètre.

## Déploiement Vercel

- Root directory : `frontend`, preset Vite.
- Variable d'environnement : `VITE_API_URL=https://copilote-michel-api.onrender.com`.
- `vercel.json` renvoie toutes les routes vers `index.html` (pas de 404 au rechargement).
