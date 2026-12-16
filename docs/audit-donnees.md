# Audit des données de Bruno

Données fictives fournies dans `data/raw/`. Ce document liste ce que contient chaque fichier et les problèmes à corriger au nettoyage.

## Suivi des devis 2026 (`SUIVI DEVIS 2026 v3 FINAL (2).xlsx`)

Feuille utilisée : « suivi devis 2026 (vrai) ». Les données commencent à la ligne 3 (ligne 1 = bandeau, ligne 2 = en-têtes).

| Colonne | Problèmes constatés | Règle de nettoyage |
| --- | --- | --- |
| N° | 3 formats : `D2026-001`, `D2`, `2026/7` ; doublons (D26, D2026-034, D39) | Normaliser en `D2026-NNN` ; garder une seule ligne par numéro |
| date | 22 vraies dates, 76 textes : `11/10`, `17-10-26`, `17/02/2026` | Convertir en date ; année absente → 2026 ; illisible → vide |
| client | Même client écrit de 2 façons : `MME PASQUIER` / `Mme Pasquier`, `M. DROUET` / `M. Drouet` | Mettre en forme standard (12 clients distincts) |
| ville | Propre (8 villes) ; un même client peut avoir des chantiers dans plusieurs villes | Ville stockée sur le devis (ville du chantier) |
| objet | Plusieurs ouvrages dans une seule case, séparés par des virgules | Découper : une ligne de devis par ouvrage |
| montant | 39 nombres, 59 textes : `"8 330€"`, `"8600 €"`, `"2910"` | Enlever espaces et €, convertir en nombre |
| TVA? | `5,5 RGE`, `5,5`, `5.5%`, `10`, `10%`, `20`, `?`, vide (22 inconnues) | 5,5 / 10 / 20 ; `?` ou vide → à vérifier |
| statut | `SIGNE`, `signé`, `ok`, `envoyé`, `relancé 2x`, `en attente`, `perdu`, `à refaire`, vide (23) | signé / en attente / perdu / à refaire / inconnu |
| relance | `2`, `oui`, `x`, vide | Nombre de relances (oui ou x → 1) |
| remarque | Texte libre | Garder tel quel |

Bilan : 101 lignes, dont 3 vides et 3 doublons.

La feuille « tarifs perso » contient les anciens prix de Bruno, différents du référentiel officiel. Elle n'est pas utilisée pour les prix. La feuille « Feuil3 » ne contient que des notes, elle est ignorée.

## Planning des poses (`planning poses 2026.xlsx`)

109 poses. Jours écrits de plusieurs façons (`lun`, `lundi`, `Mardi`, `mar`…), heures prévues et réelles parfois vides. Utile pour le brief du matin et pour l'alerte « heures de pose dépassées ».

## Export compta (`export_compta_2026_cabinet.csv`)

219 écritures. Encodage latin-1, séparateur `;`, décimales à virgule, dates au format `AAAAMMJJ`.

- 85 ventes (journal VE, compte 706000)
- 86 achats (journal AC, compte 607000)
- 48 banque (journal BQ, compte 512000)

Sert à comparer le CA réellement facturé et les devis signés.

## Référentiel (`referentiels-ateliers-michel.xlsx`)

Propre : 14 produits, 9 règles RGE/TVA, 5 accords fournisseurs. Prix en texte (`"1 470,00 €"`), à convertir. C'est la source des prix et des règles (partagée avec le graphe).

## Non traité dans la V1

Factures scannées (OCR), vieux devis PDF et notes de chantier. Les notes de chantier sont traitées par le pôle IA (pré-devis).
