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
Commande : `cd backend && pytest`. Résultat : _à compléter_.
