# Ontologie et Graphe de Connaissances — Ateliers Michel (Pôle P2 / C)

## 1. Philosophie et structuration des données
Notre base Neo4j rassemble et relie l'ensemble du savoir métier des **Ateliers Michel** (catalogue menuiserie, règles fiscales RGE et TVA, conditions fournisseurs et dossiers chantiers) sous forme d'un graphe orienté.

- **Unicité des enregistrements :** Chaque entité possède un identifiant unique garanti par des contraintes Neo4j, ce qui permet de recharger ou mettre à jour les données sans jamais créer de doublons.
- **Traçabilité totale :** Pour éviter toute approximation ou invention lors des réponses de l'assistant IA, chaque fiche et chaque lien conserve la trace exacte de son document d'origine (nom du fichier, onglet et numéro de ligne).

---

## 2. Les entités du graphe (Dictionnaire des objets)

| Objet | Identifiant unique | Informations enregistrées | Rôle dans le projet |
| :--- | :--- | :--- | :--- |
| **ProduitCatalogue** | **ref_produit** (Texte) | Désignation, dimensions standard, prix d'achat HT, prix de vente HT, temps de pose (en heures), taux horaire, coefficient thermique Uw, variantes de noms (alias) et référence catalogue | Référentiel officiel des 14 produits et harmonisation des libellés utilisés sur les devis et factures |
| **Categorie** | **nom** (Texte) | Fenêtres Alu, Fenêtres PVC, Fenêtres Bois, Baies Vitrées, Portes d'entrée, Volets Roulants, Agencement sur mesure | Permet de relier automatiquement chaque famille de produits aux règles fiscales applicables |
| **Fournisseur** | **nom** (Texte) | K-Line, Deceuninck, Bubendorff, Somfy, Millet, MenuiZ'Ouest, Fenêtralu, KPRO | Recense les fabricants partenaires ainsi que les fournisseurs facturés hors contrat |
| **AccordCadre** | **id_accord** (Texte) | Statut actif ou non, pourcentage de remise négociée, date de fin de validité | Suit les conditions commerciales et déclenche une alerte sur les accords expirés (comme Millet au 30/06/2026) |
| **RegleRGE_TVA** | **code_regle** (Texte) | Libellé de la règle, seuil thermique maximal (Uw ou Delta R), taux de TVA applicable, pourcentage de majoration de pose et texte réglementaire | Formalise les 9 règles de TVA (5,5 %, 10 %, 20 %) et les majorations liées aux contraintes de chantier (+25 %, +15 %, +10 %) |
| **Client** | **nom** (Texte) | Nom du client, catégorie (particulier ou professionnel) et contact syndic éventuel | Identifie les donneurs d'ordre (M. et Mme Gaudin, Mme Pasquier, SCI Les Tilleuls, M. Rouxel) |
| **Chantier** | **id_chantier** (Texte) | Adresse, année de construction, étage, présence d'ascenseur, contraintes d'accès et nombre de poseurs requis | Décrit les conditions réelles d'intervention qui influencent le temps de pose et le taux de TVA |
| **Devis** | **num_devis** (Texte) | Montant HT, taux de TVA appliqué, ville, date de devis, statut, nombre de relances, remarque, présence de l'attestation TVA, inclusion de la pose et anomalie relevée | Regroupe les 95 devis issus de `devis.csv` et audite les devis en anomalie (par exemple D2026-099 et D98 passés à 5,5 % sans attestation) |
| **OuvrageReleve** | **nom** (Texte) | Libellé brut de l'ouvrage relevé sur les devis | Représente les ouvrages issus de *lignes_devis.csv* sans forcer de lien inexact avec le catalogue |
| **FactureFournisseur** | **num_facture** (Texte) | Date de facture, montant HT, montant TTC et remarques comptables | Assure le suivi des achats et repère les mentions « voir avoir » (factures FA5369 et FA9615) |

---

## 3. Les liens entre les données (Dictionnaire des relations)

| Lien | Point de départ et d'arrivée | Logique métier |
| :--- | :--- | :--- |
| **APPARTIENT_A** | **ProduitCatalogue** vers **Categorie** | Classe chaque référence du catalogue dans sa famille technique |
| **FOURNI_PAR** | **ProduitCatalogue** vers **Fournisseur** | Indique quel fabricant fournit chaque produit référencé |
| **A_NEGOCIE** | **Fournisseur** vers **AccordCadre** | Rattache un fournisseur à son contrat de remise et à sa date d'échéance |
| **S_APPLIQUE_A** | **RegleRGE_TVA** vers **Categorie** | Relie les critères thermiques et taux de TVA aux familles de produits concernées |
| **A_EMIS** | **Fournisseur** vers **FactureFournisseur** | Associe chaque facture d'achat (et ses remarques éventuelles) au fournisseur émetteur |
| **POSSEDE** | **Client** vers **Chantier** | Relie un client à son lieu d'intervention et à ses contraintes terrain |
| **A_RECU_DEVIS** | **Client** vers **Devis** | Rattache les devis émis et leurs alertes au client concerné |
| **COMPORTE_LIGNE** | **Devis** vers **OuvrageReleve** | Associe chaque devis aux ouvrages commandés et à leur quantité |

---

## 4. Traçabilité des sources (Propriétés obligatoires)
Pour garantir des réponses vérifiables, **100 % des fiches et des liens** intègrent trois informations d'origine :

- **source_fichier :** le nom exact du document d'origine (par exemple **2-Referentiels-Ateliers-Michel.xlsx**, **devis_Pasquier_3.pdf**, **scan_DOC_20260452.jpg**, **note_02.txt**, **devis.csv** ou **lignes_devis.csv**).
- **source_onglet :** le nom de l'onglet Excel (**Regles_RGE_2026**, **Accords_Fournisseurs**, **Grille_Tarifs_Fournisseurs**) ou la rubrique du document.
- **source_ligne :** le numéro de ligne exact dans le fichier source.

---

## 5. Organisation du dossier graph
- **queries.cypher :** script complet d'initialisation et de chargement des règles fiscales, accords fournisseurs, produits du catalogue et cas terrain.
- **load_graph.py :** script Python permettant de charger automatiquement `queries.cypher` ainsi que les fichiers *data/clean/devis.csv* (95 devis) et *data/clean/lignes_devis.csv* (175 lignes) dans Neo4j Aura de manière sécurisée via les variables d'environnement.
- **Périmètre SQL uniquement :** les fichiers *compta.csv* et *poses.csv* restent gérés uniquement dans la base SQL (non chargés dans Neo4j).
