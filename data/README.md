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

## D'où vient chaque CSV de `clean/`

Produits par `python scripts/clean_data.py`, puis chargés dans Supabase par `python scripts/load_sql.py`.

| CSV | Source dans `raw/` | Lignes | Contenu (colonnes) | Table SQL |
| --- | --- | --- | --- | --- |
| `devis.csv` | `01-Tableurs-de-Bruno/SUIVI DEVIS 2026 v3 FINAL (2).xlsx`, onglet « suivi devis 2026 (vrai) » | 95 | numero, client, ville, date_devis, montant_ht, taux_tva, statut, nb_relances, remarque | `devis` (+ `client`) |
| `lignes_devis.csv` | même fichier, onglet « suivi devis 2026 (vrai) » : la colonne des ouvrages est découpée aux virgules, une ligne par ouvrage, quantité 1 | 175 | numero, ouvrage, quantite | `ligne_devis` |
| `poses.csv` | `01-Tableurs-de-Bruno/planning poses 2026.xlsx` | 109 | semaine, jour, equipe, client, adresse, ouvrage, heures_prevues, heures_reelles, note | `pose` |
| `compta.csv` | `02-Comptabilite/export_compta_2026_cabinet.csv` | 219 | journal, date_ecriture, compte, libelle_compte, piece, libelle, debit, credit | `ecriture_compta` |
| `produits.csv` | `referentiels-ateliers-michel.xlsx` (onglet Grille_Tarifs_Fournisseurs) | 14 | ref, categorie, fournisseur, designation, prix_vente_ht, temps_pose_h, taux_horaire_ht, uw | `produit` |
| `accords.csv` | `referentiels-ateliers-michel.xlsx` (onglet Accords_Fournisseurs) | 5 | fournisseur, actif, remise_pct, date_fin | `accord_fournisseur` |

Règles de nettoyage (numéros, dates, montants, TVA, statuts, doublons) : voir `docs/audit-donnees.md`.

## Ce qui n'est PAS dans `clean/`

Ces fichiers ne sont pas des tableaux : le script de nettoyage ne les lit pas.

| Source | Qui s'en sert | Comment |
| --- | --- | --- |
| `04-Devis-anciens/*.pdf` (5 devis) | P2 Graphe | Lus à la main ; les anomalies (TVA à 5,5 % sans attestation, pose oubliée) sont dans `graph/queries.cypher` (nœuds `Devis`) |
| `03-Factures-fournisseurs-scannees/*.jpg` (6 factures) | P2 Graphe | Lues à la main ; « voir avoir » et écarts de prix dans `graph/queries.cypher` (nœuds `FactureFournisseur`). Pas d'OCR automatique pour l'instant |
| `05-Notes-de-chantier/*.txt` (4 notes) | P3 IA + P2 | Le LLM les transforme en pré-devis ; le graphe en tire les nœuds `Chantier` |
