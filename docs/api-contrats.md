# Contrats de l'API (P4)

Figés le lundi 14 décembre. Toute modification se discute avec le front (P5) avant d'être codée.
Documentation interactive, avec des exemples à tester : `http://localhost:8000/docs`.

## Routes

| Route | Rôle | État au 14/12 | Qui branche la vraie source |
| --- | --- | --- | --- |
| `GET /health` | API en ligne, référentiel chargé | réel | — |
| `GET /kpis` | Indicateurs du tableau de bord | factice (`origine: "mock"`) | P1 : `services/activite.py`, `get_kpis` |
| `POST /ask` | Question au référentiel, réponse + sources | provisoire (accords seulement, sinon `trouve: false`) | P3 + P2 : `services/assistant.py`, `repondre` |
| `POST /quotes/preview` | Pré-devis chiffré, statut `a_valider` | réel, sur le référentiel Excel | P2 : `services/referentiel.py` passe sur Neo4j |
| `GET /alerts` | Accords qui expirent, devis sans réponse | accords réels, devis à brancher | P1 : `get_devis_sans_reponse` |
| `GET /morning-brief` | Synthèse du jour | réel (règles), à partir de /kpis et /alerts | P3 peut reformuler par LLM |

**Règle pour P1, P2 et P3** : vous remplacez le corps des fonctions de `backend/app/services/`,
sans changer leur signature ni le format renvoyé. Les routes et le front ne bougent pas.

## Format d'erreur (toujours le même)

```json
{ "error": { "code": "UNKNOWN_PRODUCT", "message": "Produit inconnu dans le référentiel : XX-01" } }
```

| Code | HTTP | Quand |
| --- | --- | --- |
| `INVALID_INPUT` | 422 | Champ manquant ou invalide (quantité 0, âge absent, question vide) |
| `UNKNOWN_PRODUCT` | 422 | Référence absente du référentiel : aucun montant n'est calculé |
| `REFERENTIEL_UNAVAILABLE` | 503 | Le référentiel ne se charge pas |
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
