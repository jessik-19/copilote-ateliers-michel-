# Preuves

« Une affirmation sans preuve ne compte pas. »

## Gain de temps
| Devis | Méthode | Temps |
| --- | --- | --- |
| Note Gaudin | À la main | 75 min (référence du planning, non mesurée) |
| Note Gaudin | Avec le copilote | 24 s d'attente de l'application (médiane), plus la relecture de Bruno, non mesurée |

Le gain n'est pas chiffré : on ne sait pas combien de temps Bruno met à relire la fiche et le pré-devis avant de valider.

Mesure du 18/12/2026 sur le site en ligne, API déjà réveillée. Un script a fait 5 fois le même parcours : note Gaudin, lecture de la note, fiche, calcul, puis « Valider ».

| Passage | Lecture de la note | Calcul du pré-devis | Total | Réessais |
| --- | --- | --- | --- | --- |
| 1 | 8,8 s | 0,2 s | 9,0 s | 1 |
| 2 | 26,1 s | 0,2 s | 26,3 s | 0 |
| 3 | 23,6 s | 0,2 s | 23,8 s | 0 |
| 4 | 91,6 s | 0,2 s | 91,8 s | 2 |
| 5 | 16,5 s | 0,2 s | 16,7 s | 0 |

- Médiane : 24 s (de 9 s à 1 min 32 s).
- Même résultat à chaque passage : 3 produits (KL-BAIE-ALU-02, PVC-FEN-CONF-04, VR-ELEC-SOMFY-09), 4 785,88 € HT, 5 049,11 € TTC.
- La lecture de la note a échoué 3 fois sur 8 appels ; « Réessayer » a toujours suffi.

## Tests

### Tests automatiques

Lancés sur `main` le 18/12.

| Partie | Commande | Résultat |
| --- | --- | --- |
| API | `cd backend && pytest` | 241 tests réussis, 6 ignorés (ils demandent l'accès à Neo4j ou une clé LLM) |
| Front | `cd frontend && npm test` | 69 tests réussis |

### Recette sur la version en ligne

Tests T01 à T14 joués sur le site et l'API en ligne, sur ordinateur et téléphone : **14 conformes sur 14, aucun bug bloquant**. Détail, chiffres et méthode : [recette.md](recette.md).

### Calcul du pré-devis et alertes (ticket #9)

Joués le 18/12 sur l'API en ligne, montants comparés au référentiel Excel.

| Test | Attendu | Résultat |
| --- | --- | --- |
| Fenêtre KL-FEN-ALU-01, logement de 48 ans | 746,50 € HT | ✅ 609,00 € de fourniture + 2,5 h × 55 € de pose (137,50 €) = 746,50 € HT. TVA 5,5 % : 41,06 €, soit 787,56 € TTC. Mêmes montants à l'écran |
| Arrondi | Au centime, au demi supérieur | ✅ 746,50 × 5,5 % = 41,0575, arrondi à 41,06 € |
| TVA 5,5 % | Produit performant, logement de plus de 2 ans | ✅ Fenêtres, baies, portes et volet Somfy, chacun avec sa règle RGE en source |
| TVA 10 % | Rénovation sans critère RGE | ✅ Volet solaire Bubendorff : sa résistance thermique (0,22) n'est pas strictement supérieure au seuil de la règle RGE-VOLET-04 (> 0,22), donc règle TVA-RENO-STD-05 |
| TVA 20 % | Logement de moins de 2 ans, local professionnel, agencement | ✅ Les trois cas à 20 %, règle TVA-NEUF-AGENC-06 |
| Accord Millet | Alerte « expiré » | ✅ Alerte critique, accord fini le 30/06/2026 |
| Devis sans réponse | Devis « en attente » de plus de 10 jours | ✅ Les 30 devis attendus, ni plus ni moins |
