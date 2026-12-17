# Scripts

- `clean_data.py` : nettoie les fichiers bruts de `data/raw/` -> `data/clean/*.csv`
- `test_clean_data.py` : tests du nettoyage (`pytest scripts/`)
- `load_sql.py` : recrée les tables (`sql/schema.sql`) et charge `data/clean/` dans PostgreSQL.
  Lit `DATABASE_URL` dans le fichier `.env` à la racine (jamais committé).

Ordre : `python scripts/clean_data.py` puis `python scripts/load_sql.py`.
Chaque script se relance sans risque (idempotent).

> Supabase : si le mot de passe contient `@`, `#`, `/`, `:` ou `?`, il faut l'encoder dans
> `DATABASE_URL` (`@` devient `%40`, `#` devient `%23`).
