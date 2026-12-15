# Graphe de connaissances (Pôle C / P2 — Ateliers Michel)

## 1. Ontologie Neo4j modélisée

### Nœuds (Labels)
- `:ProduitCatalogue` : 14 références officielles (réf., désignation, prix achat/vente, temps de pose, coefficient $U_w$)
- `:Categorie` : Fenêtres Alu, Fenêtres PVC, Fenêtres Bois, Baies Vitrées, Portes d'entrée, Volets Roulants, Agencement sur mesure
- `:Fournisseur` & `:AccordCadre` : fournisseurs référencés, remises négociées (K-Line 8 %, Deceuninck 5 %, Bubendorff 6 %, Somfy 6 %), dates de validité et alertes d'expiration (Millet expiré au 30/06/2026)
- `:RegleRGE_TVA` : 9 règles métier (éligibilité RGE 5,5 %, TVA 10 % / 20 %, majorations temps de pose chantier)
- `:Client`, `:Chantier`, `:Devis`, `:FactureFournisseur` : dossiers terrain, contraintes de pose et anomalies détectées

### Relations principales
```text
(:ProduitCatalogue)-[:APPARTIENT_A]->(:Categorie)
(:ProduitCatalogue)-[:FOURNI_PAR]->(:Fournisseur)
(:Fournisseur)-[:A_NEGOCIE]->(:AccordCadre)
(:RegleRGE_TVA)-[:S_APPLIQUE_A]->(:Categorie)
(:Fournisseur)-[:A_EMIS]->(:FactureFournisseur)
(:Client)-[:POSSEDE]->(:Chantier)
(:Client)-[:A_RECU_DEVIS]->(:Devis)
