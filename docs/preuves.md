# Preuves

« Une affirmation sans preuve ne compte pas. »

## Gain de temps
| Devis | Méthode | Temps |
| --- | --- | --- |
| Note Gaudin | À la main (référence : 75 min) | |
| Note Gaudin | Avec le copilote | |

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
