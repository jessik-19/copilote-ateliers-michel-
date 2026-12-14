# Données (toutes fictives)

`raw/` contient le pack fourni, tel quel. Ne pas le modifier à la main.

| Dossier | Contenu | Piège |
| --- | --- | --- |
| `raw/referentiels-ateliers-michel.xlsx` | 14 produits, 9 règles RGE/TVA, 5 accords fournisseurs | Prix en texte (« 1 470,00 € ») |
| `raw/01-Tableurs-de-Bruno/` | Suivi des devis 2026, planning des poses | Dates et montants saisis de dix façons, doublons, statuts variés |
| `raw/02-Comptabilite/` | Export du cabinet | CSV `;`, décimales à virgule, encodage latin-1 |
| `raw/03-Factures-fournisseurs-scannees/` | 6 factures scannées | À lire par OCR ou LLM vision |
| `raw/04-Devis-anciens/` | 5 vieux devis PDF | Mises en page et TVA incohérentes |
| `raw/05-Notes-de-chantier/` | 4 notes et un mémo vocal | Abréviations, infos manquantes |

Les scripts de `scripts/` lisent `raw/` et écrivent dans `clean/`.
