# Scripts

- `clean_devis.py` : nettoie le suivi des devis -> `data/clean/devis.csv`
- `clean_compta.py` : lit l'export compta (latin-1, `;`) -> `data/clean/compta.csv`
- `load_sql.py` : charge `data/clean/` dans PostgreSQL

Chaque script se relance sans risque (idempotent).
