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

## Tests unitaires

```bash
npm test
```

Les tests sont dans `tests/`. Ils remplacent l'API par de fausses réponses : pas besoin de lancer le backend.

## API

- L'URL vient de `VITE_API_URL` (en ligne : https://copilote-michel-api.onrender.com).
- Tous les appels passent par `src/api/client.js` : il lit le format d'erreur `{"error": {"code", "message"}}` et attend jusqu'à 90 s, car l'API gratuite sur Render peut mettre ~1 min à se réveiller.
- L'en-tête affiche l'état de `GET /health`.

## Écrans

| Route | Écran | Issue |
| --- | --- | --- |
| `/` | Tableau de bord : 4 indicateurs (`GET /kpis`), filtres période et client (`GET /clients`), montants par mois (`GET /kpis/monthly`), aperçu des alertes et question rapide | #18 |
| `/question` | Référentiel : `POST /ask`, réponse avec ses sources | #18 |
| `/pre-devis` | Pré-devis : note de chantier lue par `POST /notes/extract`, formulaire, aperçu calculé par `POST /quotes/preview`, validation par Bruno | #19 |
| `/alertes` | Alertes lues dans `GET /alerts`, de la plus urgente à la moins urgente | #19 |
| `/brief` | Brief du matin : `GET /morning-brief`, à la demande, avec les chantiers de la semaine choisie | #19 |

### Comportement des écrans

- **Chargement et erreurs** : `src/components/RequestStates.jsx` affiche l'attente, puis un message clair avec un bouton « Réessayer » si l'appel échoue.
- **Écrans en lecture seule** : le hook `src/hooks/useApi.js` appelle une route GET et renvoie `status`, `data`, `error`, `isUpdating` et `reload`. Quand un filtre change, les anciennes valeurs restent affichées, estompées, jusqu'à l'arrivée des nouvelles.
- **Tableau de bord** : un bandeau « Chiffres d'exemple » s'affiche tant que l'API renvoie `origine: "mock"`. Il disparaît avec les données SQL (`origine: "sql"`).
- **Question** : si l'API renvoie `trouve: false`, l'écran affiche « Information absente du référentiel ». Une question doit faire entre 3 et 500 caractères.
- **Pré-devis** : le front ne calcule aucun montant. Modifier le formulaire efface l'aperçu, pour ne jamais valider un prix périmé. L'impression n'est possible qu'après le clic sur « Valider ».
- **Validation du pré-devis** : elle reste à l'écran. Rien n'est envoyé au client ni enregistré, car l'API n'a pas de route pour cela.
- **Note de chantier** : Bruno colle sa note (ou un des 4 exemples de `src/data/sampleNotes.js`, tirés du jeu de données) puis clique sur « Transformer en fiche ». La fiche remplit le formulaire : la `requete` si `pret` vaut `true`, sinon la `fiche`. Une valeur absente ou un produit hors catalogue laisse le champ vide. L'écran liste ce qu'il reste à compléter (`bloquants`), à confirmer (`a_confirmer`), les informations manquantes et les lignes non reprises. Le prix reste calculé par `POST /quotes/preview`.
- **Liste des produits** : `src/data/products.js` reprend les références et désignations du référentiel, sans les prix. Elle est à mettre à jour à la main si le référentiel change.
- **Chantiers de la semaine** : le brief liste les poses de la semaine (`semaine`, `chantiers`). L'écran part de la semaine en cours, écrite en dates (« Du lundi 14 déc. au vendredi 18 déc. 2026 », numéro S51 en petit) ; les flèches passent à la semaine précédente ou suivante. Une fois le brief affiché, changer de semaine le régénère.
- **Brief du matin** : il affiche aussi le bandeau « Chiffres d'exemple », d'après le champ `origine` de `GET /kpis`.
- **Filtres du tableau de bord** : la période se choisit en trois listes, Année, puis Trimestre ou Mois (un trimestre et un mois s'excluent), tirées de `GET /kpis/monthly`. Avec le client (`GET /clients`), elle est envoyée à `GET /kpis` en `periode` et `client`. « Effacer les filtres » revient à toutes les données.
- **Montants par mois** : barres empilées, signé HT en noyer et en attente HT en chêne clair, total en k€ au-dessus. Le graphique suit le filtre client ; les mois hors de la période choisie sont estompés. Un tableau masqué reprend les montants pour les lecteurs d'écran.

### Style

Le style suit la maquette : en-tête en chêne, mètre pliant et fenêtre à deux battants pour les indicateurs.

- **Couleurs, polices et boutons** : variables et classes communes dans `src/index.css`.
- **Textures** : `src/assets/` contient le chêne et le mètre, créés pour le projet.
- **Croquis** : `src/components/ProductSketch.jsx` dessine le type de produit, d'après `shape` et `material` dans `src/data/products.js`. Ils sont indicatifs, sans dimensions.
- **Alertes** : les alertes critiques passent en premier, puis les accords, puis les devis à relancer. Les devis à relancer affichent leur montant HT et leur nombre de relances (`montant_ht`, `nb_relances`), absents pour les accords.

## Déploiement Vercel

- Root directory : `frontend`, preset Vite.
- Variable d'environnement : `VITE_API_URL=https://copilote-michel-api.onrender.com`.
- `vercel.json` renvoie toutes les routes vers `index.html` (pas de 404 au rechargement).
