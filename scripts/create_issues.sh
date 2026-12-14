#!/usr/bin/env bash
# Crée les issues du plan sur GitHub. Usage : ./scripts/create_issues.sh <owner>/<repo>
# Nécessite le CLI GitHub (gh) connecté : gh auth login
set -euo pipefail
REPO="$1"
tail -n +2 docs/issues.tsv | while IFS=$'\t' read -r titre role jour; do
  gh issue create --repo "$REPO" --title "$titre" --body "Rôle : $role · Jour prévu : $jour"
done
