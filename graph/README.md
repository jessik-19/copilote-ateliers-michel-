# Graphe de connaissances (rôle C)

Ontologie de départ (à compléter) :

```
(:Produit)-[:FOURNI_PAR]->(:Fournisseur)
(:Fournisseur)-[:A_ACCORD]->(:Accord {remise, date_fin})
(:Produit)-[:RELEVE_DE]->(:Regle {code, seuil_uw})
(:Regle)-[:APPLIQUE]->(:TauxTVA {taux})
(:Regle)-[:EXIGE]->(:Mention)
(:Regle)-[:SOURCE]->(:TexteReglementaire)
```

Exemple de règle rendue explicite : un produit avec Uw ≤ 1,30, posé dans un logement de plus de 2 ans,
relève de RGE-FEN-01, donc TVA 5,5 %.

Fichiers prévus : `load_graph.py` (chargement depuis le référentiel, rejouable), `queries.cypher`.
