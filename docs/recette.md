# Recette de bout en bout

Recette faite le **jeudi 17 décembre 2026**, sur la version en ligne :

- Site : https://copilote-ateliers-michel-frontend.vercel.app
- API : https://copilote-michel-api.onrender.com (version 0.3.1)

Méthode :

- **Données** : les chiffres de l'API sont comparés à un calcul fait à la main sur `data/clean/devis.csv` et `data/clean/accords.csv`, avec les définitions de `docs/api-contrats.md`.
- **Montants** : les pré-devis sont recalculés à la main à partir du référentiel Excel (`data/raw/referentiels-ateliers-michel.xlsx`).
- **Écrans** : le parcours est joué dans un navigateur sur ordinateur (1280 px) et en format téléphone (390 px).
- **Pannes** : l'API est coupée volontairement dans le navigateur pour voir comment réagit chaque écran.

## Résultats

| Test | Ce qu'on vérifie | Résultat | Statut |
| --- | --- | --- | --- |
| T01 | Tableau de bord `/kpis` | 30 devis en cours, 210 450 € en cours, 44,8 % de transformation, 157 238 € signés : identique au calcul sur les données, et identique à l'écran | ✅ Conforme |
| T02 | Filtres du tableau de bord | 4 périodes et 3 clients testés : tous identiques au calcul. Client inconnu : tout à 0. Période mal écrite : refusée (422) | ✅ Conforme |
| T03 | Question TVA/RGE | « TVA d'une baie vitrée, maison de 1978 » : 5,5 %, source RGE-BAIE-02 affichée | ✅ Conforme |
| T04 | Question inconnue | « Téléphone du syndic » : « Information absente du référentiel », aucune source inventée | ✅ Conforme |
| T05 | 10 questions métier | Réponses consignées par P3, verdicts et comparaison avec le tableur faits par P2 et P1 dans `docs/questions-test_r.md` : 9 correctes, 1 partielle (question 1), source juste à chaque fois | ✅ Conforme, une limite notée (question 1) |
| T06 | Pré-devis standard | Baie K-Line avec dépose : 1 779,38 € HT, 97,87 € de TVA, 1 877,25 € TTC. Montants recalculés à la main : justes | ✅ Conforme |
| T07 | Pré-devis incomplet | Formulaire vide : bloqué, aucun calcul demandé. Âge absent, quantité 0, client vide, aucune ligne : refusés (422). Produit inconnu : refusé, aucun montant | ✅ Conforme |
| T08 | Validation humaine | Aucun bouton d'envoi. Statut « Brouillon à valider par Bruno », puis « Validé par Bruno » après le clic, sans aucun appel à l'API | ✅ Conforme |
| T09 | Alertes | 30 devis à relancer : exactement les devis « en attente » de plus de 10 jours. 5 accords : Millet expiré (critique), 4 accords qui finissent dans 14 jours | ✅ Conforme |
| T10 | Brief du matin | « 35 alertes dont 1 critique, 30 devis en attente » : cohérent avec les indicateurs et les alertes du jour | ✅ Conforme, défaut d'affichage noté plus bas |
| T11 | Erreur API ou LLM | API coupée : message « Impossible de joindre l'API » et bouton « Réessayer » sur les 5 écrans, aucune page cassée. LLM indisponible : message clair | ✅ Conforme |
| T12 | Déploiement externe | Site et API publics, ouverts depuis un poste de l'équipe, sur ordinateur et en format téléphone | ✅ Conforme |
| T13 | Sécurité minimale | Aucune clé dans l'historique Git, `.env` ignorés, entrées contrôlées (422), API fermée aux autres sites (CORS) | ✅ Conforme |
| T14 | Parcours complet | Tableau de bord → question → pré-devis → alertes → brief, sans échec ni erreur, sur ordinateur et téléphone | ✅ Conforme |

**Bilan : 14 tests conformes sur 14. Aucun bug bloquant.**

Tests automatiques, lancés sur `main` le même jour :

- API : `cd backend && pytest`, 241 tests réussis, 6 ignorés (ils demandent une base Neo4j ou un LLM).
- Front : `cd frontend && npm test`, 65 tests réussis.

## Détail des tests

### T01 et T02 : tableau de bord

Valeurs attendues calculées sur `data/clean/devis.csv` (95 devis) :

- devis en cours = statut « en attente » ;
- taux de transformation = signés ÷ (signés + perdus + en attente).

| Filtre | Devis en cours | Montant en cours | Transformation | CA signé |
| --- | --- | --- | --- | --- |
| Aucun | 30 | 210 450 € | 44,8 % | 157 238 € |
| Année 2026 | 30 | 210 450 € | 44,8 % | 157 238 € |
| T1 2026 | 6 | 44 108 € | 46,7 % | 34 114 € |
| T4 2026 | 8 | 59 445 € | 47,4 % | 37 466 € |
| Novembre 2026 | 3 | 28 590 € | 50,0 % | 18 086 € |
| Mme Pasquier | 2 | 12 446 € | 40,0 % | 9 756 € |
| SCI Les Tilleuls (écrit en minuscules) | 1 | 6 870 € | 33,3 % | 3 060 € |

Autres contrôles :

- La somme des montants signés du graphique par mois (157 238 €) est égale au CA signé.
- La liste des clients (12 noms) est la même que dans les données.
- Le 17/12, l'API lisait le fichier de secours (`origine: "csv"`). Le 18/12, elle lit PostgreSQL (`origine: "sql"`). Tests T01, T02 et T09 rejoués le 18/12 : mêmes chiffres.

### T05 : les 10 questions de Bruno

Détail dans `docs/questions-test_r.md`.

- **Questions 2 à 9 : correctes**, source juste. Petites omissions sur la 7 (dates de fin des accords) et la 8 (écart de prix entre les deux factures non signalé).
- **Question 1 : partielle.** Le taux est juste (5,5 %, source RGE-BAIE-02), mais la réponse ne rappelle pas les conditions : seuil Uw et attestation TVA réduite.
- **Question 10 : refus propre**, aucune source inventée.
- **Comparaison avec un LLM qui reçoit le tableur** : le tableur seul couvre environ 6 questions sur 10. Les devis PDF, les factures et les notes n'y sont pas.

### T03 et T04 : questions au référentiel

- `POST /ask` avec « Quel taux de TVA pour une baie vitrée dans une maison de 1978 ? » :
  - réponse « 5,5 % » ;
  - source RGE-BAIE-02, affichée sous la réponse.
- Deux questions sans réponse dans les données (téléphone du syndic, TVA des piscines en Corse) :
  - réponse « Je n'ai pas de source vérifiable… » ;
  - `trouve: false`, aucune source ;
  - l'écran affiche « Information absente du référentiel ».

### T06 : pré-devis recalculé à la main

Chantier au 3e étage sans ascenseur : 2 baies K-Line avec dépose, et 3 fenêtres PVC Deceuninck.

| Produit | Fourniture | Pose | HT | TVA | TTC |
| --- | --- | --- | --- | --- | --- |
| KL-BAIE-ALU-02 × 2 | 1 470 € × 2 = 2 940,00 € | 4,5 h × 2 × (1 + 25 % + 15 %) × 55 € = 693,00 € | 3 633,00 € | 5,5 % : 199,82 € | 3 832,82 € |
| PVC-FEN-CONF-04 × 3 | 435 € × 3 = 1 305,00 € | 2 h × 3 × (1 + 15 %) × 55 € = 379,50 € | 1 684,50 € | 5,5 % : 92,65 € | 1 777,15 € |
| **Total** | | | **5 317,50 €** | **292,47 €** | **5 609,97 €** |

Les montants de l'API sont identiques, au centime près, arrondi compris. Les majorations viennent du référentiel :

- MAJ-CHNT-DEPOSE-07 : +25 % ;
- MAJ-CHNT-ACCES-08 : +15 %.

### T07 et T08 : garde-fous du pré-devis

Requêtes refusées par l'API (422), sans aucun montant renvoyé :

- âge du logement absent ;
- quantité à 0 ;
- client vide ;
- aucune ligne ;
- produit inconnu (code `UNKNOWN_PRODUCT`).

Chaque pré-devis renvoyé a :

- `statut: "a_valider"` ;
- `envoi_autorise: false`.

À l'écran, il n'existe aucun bouton d'envoi. « Valider » pose seulement le tampon « Validé par Bruno » et permet l'impression.

### T09 et T10 : alertes et brief

Date de référence : 17/12/2026.

- **Devis à relancer** : les 30 devis « en attente » datés de plus de 10 jours. Chaque alerte reprend le montant HT du devis.
- **Accords fournisseurs** :
  - Millet Portes & Fenêtres, expiré le 30/06/2026 : alerte critique ;
  - K-Line, Deceuninck, Bubendorff et Somfy / Bubendorff, qui finissent le 31/12/2026 : alerte « à surveiller ».
- **Brief du matin** :
  - les chiffres du résumé correspondent aux indicateurs (30 devis en attente) et aux alertes (35, dont 1 critique) ;
  - la semaine 49 liste bien 2 chantiers.

### T11 : pannes

| Écran | API coupée |
| --- | --- |
| Tableau de bord | « Impossible de joindre l'API. Vérifiez votre connexion. » + Réessayer |
| Référentiel | même message + Réessayer |
| Pré-devis | même message + Réessayer, le formulaire reste rempli |
| Alertes | même message + Réessayer |
| Brief du matin | même message + Réessayer |

Avec un LLM indisponible (erreur 503 simulée), l'écran Référentiel affiche le message renvoyé par l'API et le bouton Réessayer. Aucune erreur JavaScript n'est apparue.

### T13 : sécurité

- **Fichiers `.env`** : seuls les `.env.example` sont dans Git, et `.env` est ignoré.
- **Historique Git** : recherche de clés (Groq, OpenAI, Google, jetons, adresses de base avec mot de passe) dans tout l'historique. Seuls des exemples fictifs ressortent (`user:password`).
- **Contrôle des entrées** : question trop courte, note vide ou de plus de 5 000 caractères, semaine invalide : refusées avec un message clair (422).
- **CORS** : l'API ne répond qu'au site Vercel. Une autre origine est refusée.

## Problèmes trouvés

| Problème | Gravité | Pôle | Suivi |
| --- | --- | --- | --- |
| Le texte du brief affiche les nombres au format anglais (« 210450.00 € HT », « 44.8 % ») et des pluriels entre parenthèses (« alerte(s) », « chantier(s) prévu(s) ») | Mineure, non bloquante | P4 backend (`app/services/brief.py`) | Ticket #81, correction proposée dans la PR #87 |
| Question 1 : le bon taux de TVA, mais sans ses conditions (seuil Uw, attestation) | Mineure | P3 IA | Notée comme limite |

## Point à compléter par un autre pôle

- **Chrono du gain de temps** (`docs/preuves.md`, ticket #10).
