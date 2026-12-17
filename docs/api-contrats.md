# Contrats de l'API (P4)

Figés le lundi 14 décembre. Toute modification se discute avec le front (P5) avant d'être codée.
Documentation interactive, avec des exemples à tester : `http://localhost:8000/docs`.

## Routes

| Route | Rôle | État au 14/12 | Qui branche la vraie source |
| --- | --- | --- | --- |
| `GET /health` | API en ligne, référentiel chargé | réel | — |
| `GET /kpis` | Indicateurs du tableau de bord | réel : base Supabase (`origine: "sql"`), secours sur les devis nettoyés (`"csv"`) | — |
| `POST /ask` | Question au référentiel, réponse + sources | provisoire (accords seulement, sinon `trouve: false`) | P3 + P2 : `services/assistant.py`, `repondre` |
| `POST /quotes/preview` | Pré-devis chiffré, statut `a_valider` | réel, sur le référentiel Excel | P2 : `services/referentiel.py` passe sur Neo4j |
| `GET /alerts` | Accords qui expirent, devis sans réponse | réel (accords + devis en attente > 10 jours) | — |
| `GET /morning-brief` | Synthèse du jour | réel (règles), à partir de /kpis et /alerts | P3 peut reformuler par LLM |
| `POST /notes/extract` | Note de chantier → fiche structurée + requête de pré-devis | réel si `GRAPHRAG_ACTIF=1`, sinon 503 `EXTRACTION_DISABLED` | Extraction : P3 (`app/ia/extraction.py`) |

**Règle pour P1, P2 et P3** : vous remplacez le corps des fonctions de `backend/app/services/`,
sans changer leur signature ni le format renvoyé. Les routes et le front ne bougent pas.

## Ajouts du 16/12, demandés par le front (maquette de P5)

Rien n'est retiré ni renommé : les champs existants restent identiques, seuls des champs et des routes s'ajoutent.

| Route | Ajout | Source |
| --- | --- | --- |
| `GET /kpis?periode=…&client=…` | Filtres facultatifs, mêmes champs qu'avant. `periode` vaut `2026`, `2026-T4` ou `2026-11` (date du devis) ; `client` = nom exact, sans tenir compte des majuscules. Client inconnu : indicateurs à 0. | devis |
| `GET /clients` | Liste des noms de clients, triée : `["Copro. Résidence du Lac", "M. Drouet", …]` | devis |
| `GET /kpis/monthly` | `[{"mois": "2026-01", "signe_ht": 0, "en_attente_ht": 0}, …]`, tous les mois du premier au dernier devis, sans trou. Mêmes filtres que `/kpis`. | devis |
| `GET /alerts` | `montant_ht` et `nb_relances` sur les alertes `devis_sans_reponse` (`null` pour les accords) | devis |
| `GET /morning-brief?semaine=S49` | `semaine` et `chantiers` : `[{"jour", "equipe", "client", "adresse", "ouvrage", "heures_prevues"}]`, du lundi au vendredi. Sans paramètre : semaine en cours. Aucune pose : liste vide. | `data/clean/poses.csv` |

Erreurs : une `periode` ou une `semaine` mal écrite renvoie 422 `INVALID_INPUT` ; un fichier de données absent, 503 `DATA_UNAVAILABLE`.

**Non prévu (limite connue)** : la modification du référentiel (produits, règles, accords) depuis le site.
L'API est publique et sans connexion : n'importe qui pourrait changer les prix. Et sur Render, le fichier
Excel serait réinitialisé à chaque redéploiement.

## Format d'erreur (toujours le même)

```json
{ "error": { "code": "UNKNOWN_PRODUCT", "message": "Produit inconnu dans le référentiel : XX-01" } }
```

| Code | HTTP | Quand |
| --- | --- | --- |
| `INVALID_INPUT` | 422 | Champ manquant ou invalide (quantité 0, âge absent, question vide) |
| `UNKNOWN_PRODUCT` | 422 | Référence absente du référentiel : aucun montant n'est calculé |
| `REFERENTIEL_UNAVAILABLE` | 503 | Le référentiel ne se charge pas |
| `DATA_UNAVAILABLE` | 503 | Les données des devis ne se chargent pas |
| `EXTRACTION_DISABLED` | 503 | `/notes/extract` appelé sans `GRAPHRAG_ACTIF=1` |
| `EMPTY_NOTE`, `NOTE_TOO_LONG` | 422 | Note vide ou de plus de 5 000 caractères |
| `LLM_UNAVAILABLE`, `GRAPH_UNAVAILABLE`, `CATALOG_EMPTY` | 503 | Le LLM ou le graphe ne répond pas |
| `INVALID_LLM_OUTPUT` | 502 | Le LLM a renvoyé une réponse illisible |
| `NOT_FOUND` | 404 | Route inconnue |
| `INTERNAL_ERROR` | 500 | Erreur non prévue (détail dans les logs, pas dans la réponse) |

## Exemple : pré-devis

```json
POST /quotes/preview
{
  "chantier": { "client": "M. et Mme Gaudin", "age_logement_ans": 48, "etage": 0, "ascenseur": false, "hyper_centre": false },
  "lignes": [ { "ref_produit": "KL-BAIE-ALU-02", "quantite": 1, "depose_totale": true } ]
}
```

Réponse (extrait) : `total_ht` 1779.38, `total_tva` 97.87, `total_ttc` 1877.25, TVA 5,5 % (RGE-BAIE-02),
pose majorée de 25 % (MAJ-CHNT-DEPOSE-07), `statut` "a_valider", `envoi_autorise` false.
Chaque ligne liste ses `sources` et les `mentions_obligatoires` à reprendre sur le devis.

## Règles du calcul

- Fourniture = prix de vente de base HT × quantité.
- Pose = temps de pose × quantité × (1 + majorations) × taux horaire.
- TVA par ligne : 20 % si agencement, local professionnel ou logement de moins de 2 ans ;
  5,5 % si la performance du produit respecte le seuil de sa règle RGE ; 10 % sinon.
- Arrondi au centime, au demi supérieur, sur chaque montant de ligne.
- Les hypothèses retenues sont renvoyées dans le champ `hypotheses` et doivent figurer dans les limites du README.

## Définitions des indicateurs (validées par P1)

- **Devis en cours** : statut « en attente ».
- **Taux de transformation** : signés ÷ (signés + perdus + en attente). Un devis en attente n'est pas signé :
  l'exclure gonflerait le taux. Les devis « à refaire » et « inconnu » sont exclus.
  Sur les données nettoyées : 30 ÷ 67 = 44,8 %.
- **Devis sans réponse** : statut « en attente » et date du devis antérieure de plus de 10 jours
  (pas de date d'envoi distincte dans les données).

## Parcours « note de chantier » (module 1)

1. Bruno colle sa note : `POST /notes/extract` avec `{"note": "..."}`.
2. L'API renvoie la `fiche` (ce que l'IA a lu, `null` quand c'est absent de la note), les `bloquants`
   (à compléter avant de chiffrer), les valeurs `a_confirmer` et, si `pret` vaut `true`, la `requete`.
3. Bruno vérifie ou corrige la fiche dans le formulaire, puis le front envoie la requête à `POST /quotes/preview`.
4. Le prix est calculé par le code, et le devis reste `a_valider` : rien n'est envoyé au client.
