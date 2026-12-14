# Règles de travail

## Branches
- `main` est protégée : jamais de push direct, tout passe par une pull request.
- Une branche par tâche (une issue) :
  - `feat/<sujet>` nouvelle fonctionnalité (ex. `feat/dashboard-kpi`)
  - `fix/<sujet>` correction
  - `data/<sujet>` nettoyage ou chargement de données
  - `docs/<sujet>` documentation

```bash
git switch main && git pull
git switch -c feat/dashboard-kpi
# ... travail ...
git add . && git commit -m "feat: requête taux de signature"
git push -u origin feat/dashboard-kpi   # puis ouvrir la PR sur GitHub
```

## Commits
Format : `type: ce qui change`, au présent, court.
Types : `feat`, `fix`, `data`, `docs`, `test`, `chore`.

## Pull requests
- Une PR = une issue (`Closes #12` dans la description).
- Relue et approuvée par **une personne d'un autre rôle** avant fusion.
- Fusion en « Squash and merge ».
- Après fusion : vérifier que l'URL en ligne marche toujours.

## Secrets
- Les clés vont dans `.env` (ignoré par Git). Seul `.env.example` est versionné.
- Une clé committée par erreur = on la régénère tout de suite (la supprimer du code ne suffit pas).

## Données
- Uniquement les données fictives fournies.
- `data/raw/` ne se modifie jamais à la main : les scripts lisent `raw/` et écrivent dans `clean/`.
