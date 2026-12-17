// 1. Contraintes d'unicité (Clés primaires)
CREATE CONSTRAINT regle_code IF NOT EXISTS FOR (r:RegleRGE_TVA) REQUIRE r.code_regle IS UNIQUE;
CREATE CONSTRAINT prod_ref IF NOT EXISTS FOR (p:ProduitCatalogue) REQUIRE p.ref_produit IS UNIQUE;
CREATE CONSTRAINT fourn_nom IF NOT EXISTS FOR (f:Fournisseur) REQUIRE f.nom IS UNIQUE;
CREATE CONSTRAINT cat_nom IF NOT EXISTS FOR (c:Categorie) REQUIRE c.nom IS UNIQUE;
CREATE CONSTRAINT accord_id IF NOT EXISTS FOR (ac:AccordCadre) REQUIRE ac.id_accord IS UNIQUE;
CREATE CONSTRAINT devis_num IF NOT EXISTS FOR (d:Devis) REQUIRE d.num_devis IS UNIQUE;
CREATE CONSTRAINT chantier_id IF NOT EXISTS FOR (ch:Chantier) REQUIRE ch.id_chantier IS UNIQUE;
CREATE CONSTRAINT client_nom IF NOT EXISTS FOR (cl:Client) REQUIRE cl.nom IS UNIQUE;
CREATE CONSTRAINT facture_num IF NOT EXISTS FOR (ff:FactureFournisseur) REQUIRE ff.num_facture IS UNIQUE;

// 2. Chargement des 9 règles RGE, TVA et majorations de chantier
UNWIND [
  {code: 'RGE-FEN-01', cat: 'Eligibilité RGE Fenêtres', cible: 'Fenêtres', seuil_uw: 1.30, tva: 5.5, maj_pose: 0.0, source_reg: 'CGI Art. 278-0 bis A / CITE-MaPrimeRénov 2026', ligne: 2},
  {code: 'RGE-BAIE-02', cat: 'Eligibilité RGE Baies Coulissantes', cible: 'Baies Vitrées', seuil_uw: 1.40, tva: 5.5, maj_pose: 0.0, source_reg: 'Arrêté du 17 novembre 2020 modifié 2026', ligne: 3},
  {code: 'RGE-PORTE-03', cat: 'Eligibilité RGE Portes d Entrée', cible: 'Portes d entrée', seuil_uw: 1.40, tva: 5.5, maj_pose: 0.0, source_reg: 'CGI Art. 278-0 bis A', ligne: 4},
  {code: 'RGE-VOLET-04', cat: 'Eligibilité Volets Isolants', cible: 'Volets Roulants', seuil_uw: null, delta_r_min: 0.22, tva: 5.5, maj_pose: 0.0, source_reg: 'CGI Annexe 4 Art. 18 bis', ligne: 5},
  {code: 'TVA-RENO-STD-05', cat: 'TVA Rénovation Non-RGE', cible: 'Toutes', seuil_uw: null, tva: 10.0, maj_pose: 0.0, source_reg: 'CGI Art. 279-0 bis', ligne: 6},
  {code: 'TVA-NEUF-AGENC-06', cat: 'TVA Taux Normal 20%', cible: 'Agencement sur mesure', seuil_uw: null, tva: 20.0, maj_pose: 0.0, source_reg: 'CGI Art. 256 et 278', ligne: 7},
  {code: 'MAJ-CHNT-DEPOSE-07', cat: 'Majoration Dépose Totale', cible: 'Chantier', seuil_uw: null, tva: null, maj_pose: 25.0, source_reg: 'DTU 36.5 Mise en œuvre des fenêtres', ligne: 8},
  {code: 'MAJ-CHNT-ACCES-08', cat: 'Majoration Étage sans Ascenseur', cible: 'Chantier', seuil_uw: null, tva: null, maj_pose: 15.0, source_reg: 'Conditions Générales FFB / CAPEB', ligne: 9},
  {code: 'MAJ-CHNT-CENTRE-09', cat: 'Majoration Accès Hyper-Centre', cible: 'Chantier', seuil_uw: null, tva: null, maj_pose: 10.0, source_reg: 'Réglementation Voirie & Charte ABF', ligne: 10}
] AS r
MERGE (reg:RegleRGE_TVA {code_regle: r.code})
SET reg.categorie_regle = r.cat,
    reg.seuil_uw_max = r.seuil_uw,
    reg.delta_r_min = r.delta_r_min,
    reg.taux_tva_applicable = r.tva,
    reg.majoration_temps_pose_pct = r.maj_pose,
    reg.source_reglementaire = r.source_reg,
    reg.source_fichier = '2-Referentiels-Ateliers-Michel.xlsx',
    reg.source_onglet = 'Regles_RGE_2026',
    reg.source_ligne = r.ligne;

// 3. Chargement des 5 accords-cadres fournisseurs (dont Millet expiré au 30/06/2026)
UNWIND [
  {nom: 'K-Line', actif: true, remise: 8.0, fin: '2026-12-31', ligne: 2},
  {nom: 'Deceuninck', actif: true, remise: 5.0, fin: '2026-12-31', ligne: 3},
  {nom: 'Bubendorff', actif: true, remise: 6.0, fin: '2026-12-31', ligne: 4},
  {nom: 'Somfy / Bubendorff', actif: true, remise: 6.0, fin: '2026-12-31', ligne: 5},
  {nom: 'Millet Portes & Fenêtres', actif: false, remise: 0.0, fin: '2026-06-30', ligne: 6}
] AS a
MERGE (f:Fournisseur {nom: a.nom})
MERGE (ac:AccordCadre {id_accord: 'ACC-' + a.nom})
SET ac.accord_actif = a.actif,
    ac.remise_negociee_pct = a.remise,
    ac.date_fin_accord = date(a.fin),
    ac.source_fichier = '2-Referentiels-Ateliers-Michel.xlsx',
    ac.source_onglet = 'Accords_Fournisseurs',
    ac.source_ligne = a.ligne
MERGE (f)-[:A_NEGOCIE {source_fichier: '2-Referentiels-Ateliers-Michel.xlsx', source_onglet: 'Accords_Fournisseurs', source_ligne: a.ligne}]->(ac);

// 4. Chargement des 14 produits du catalogue officiel
UNWIND [
  {ref: 'KL-FEN-ALU-01', cat: 'Fenêtres Alu', fourn: 'K-Line', des: 'Fenêtre 2 vantaux ouvrant caché KL-AIR', dim: '115 x 100 cm', pa: 420.0, pv: 609.0, pose_h: 2.5, tx_h: 55.0, uw: 1.30, src_cat: 'Tarif K-Line 2025 p. 42', ligne: 2},
  {ref: 'KL-BAIE-ALU-02', cat: 'Baies Vitrées', fourn: 'K-Line', des: 'Baie coulissante 2 vantaux alu à rupture thermique', dim: '215 x 210 cm', pa: 980.0, pv: 1470.0, pose_h: 4.5, tx_h: 55.0, uw: 1.40, src_cat: 'Tarif K-Line 2025 p. 78', ligne: 3},
  {ref: 'KL-PORTE-ALU-03', cat: 'Portes d entrée', fourn: 'K-Line', des: 'Porte d entrée monobloc alu 72mm modèle Graphik', dim: '215 x 90 cm', pa: 1450.0, pv: 2030.0, pose_h: 4.0, tx_h: 55.0, uw: 1.10, src_cat: 'Tarif K-Line Collection Portes p. 15', ligne: 4},
  {ref: 'PVC-FEN-CONF-04', cat: 'Fenêtres PVC', fourn: 'Deceuninck', des: 'Fenêtre PVC 2 vantaux profil Elegant ThermoFibra', dim: '125 x 120 cm', pa: 290.0, pv: 435.0, pose_h: 2.0, tx_h: 55.0, uw: 1.15, src_cat: 'Catalogue Deceuninck Pro 2025', ligne: 5},
  {ref: 'PVC-PORTE-FEN-05', cat: 'Fenêtres PVC', fourn: 'Deceuninck', des: 'Porte-fenêtre PVC 2 vantaux avec soubassement', dim: '215 x 120 cm', pa: 480.0, pv: 710.40, pose_h: 3.0, tx_h: 55.0, uw: 1.20, src_cat: 'Catalogue Deceuninck Pro 2025', ligne: 6},
  {ref: 'BOIS-FEN-CHENE-06', cat: 'Fenêtres Bois', fourn: 'Atelier Michel (Fabrication)', des: 'Fenêtre bois Chêne de France à l ancienne gueule-de-loup', dim: '135 x 100 cm', pa: 720.0, pv: 1152.0, pose_h: 3.5, tx_h: 60.0, uw: 1.30, src_cat: 'Fiche Atelier Fabrication Interne 2025', ligne: 7},
  {ref: 'BOIS-PORTE-MASSIF-07', cat: 'Portes d entrée', fourn: 'Atelier Michel (Fabrication)', des: 'Porte d entrée Chêne massif fermette isolée RGE', dim: '215 x 90 cm', pa: 1680.0, pv: 2604.0, pose_h: 5.0, tx_h: 60.0, uw: 1.25, src_cat: 'Fiche Atelier Fabrication Interne 2025', ligne: 8},
  {ref: 'VR-SOLAIRE-BUB-08', cat: 'Volets Roulants', fourn: 'Bubendorff', des: 'Volet roulant solaire ID4 autonome alu extrudé', dim: '120 x 120 cm', pa: 360.0, pv: 522.0, pose_h: 1.5, tx_h: 55.0, uw: 0.22, src_cat: 'Tarif Bubendorff Solaire 2025', ligne: 9},
  {ref: 'VR-ELEC-SOMFY-09', cat: 'Volets Roulants', fourn: 'Somfy / Bubendorff', des: 'Volet roulant motorisé radio io caisson bloc-baie', dim: '215 x 210 cm', pa: 490.0, pv: 710.50, pose_h: 2.0, tx_h: 55.0, uw: 0.25, src_cat: 'Tarif Motorisation io 2025', ligne: 10},
  {ref: 'AGENC-DRESSING-10', cat: 'Agencement sur mesure', fourn: 'Atelier Michel (Fabrication)', des: 'Dressing sur mesure mélaminé Egger 19mm avec penderie', dim: '250 x 200 cm', pa: 1250.0, pv: 2062.50, pose_h: 7.0, tx_h: 60.0, uw: null, src_cat: 'Barème Agencement Interne 2025', ligne: 11},
  {ref: 'AGENC-BIBLIO-12', cat: 'Agencement sur mesure', fourn: 'Atelier Michel (Fabrication)', des: 'Bibliothèque murale sur mesure chêne plaqué et LED intégrées', dim: '260 x 300 cm', pa: 1850.0, pv: 3052.50, pose_h: 8.5, tx_h: 60.0, uw: null, src_cat: 'Barème Agencement Interne 2025', ligne: 12},
  {ref: 'BOIS-FEN-MELEZE-13', cat: 'Fenêtres Bois', fourn: 'Millet Portes & Fenêtres', des: 'Fenêtre bois Mélèze ouvrant 68mm double vitrage gaz argon', dim: '145 x 110 cm', pa: 610.0, pv: 902.80, pose_h: 3.0, tx_h: 55.0, uw: 1.25, src_cat: 'Tarif Millet Bois 2025', ligne: 13},
  {ref: 'KL-BAIE-GALAND-14', cat: 'Baies Vitrées', fourn: 'K-Line', des: 'Baie alu à galandage 1 vantail KL-AIR (refoulement cloison)', dim: '215 x 150 cm', pa: 1120.0, pv: 1680.0, pose_h: 5.0, tx_h: 55.0, uw: 1.40, src_cat: 'Tarif K-Line Galandage 2025', ligne: 14},
  {ref: 'PVC-OSCILLO-015', cat: 'Fenêtres PVC', fourn: 'Deceuninck', des: 'Fenêtre 1 vantail oscillo-battant PVC profil ThermoFibra', dim: '95 x 80 cm', pa: 210.0, pv: 319.20, pose_h: 1.8, tx_h: 55.0, uw: 1.15, src_cat: 'Catalogue Deceuninck Pro 2025', ligne: 15}
] AS p
MERGE (prod:ProduitCatalogue {ref_produit: p.ref})
SET prod.designation = p.des,
    prod.dimensions_standard = p.dim,
    prod.prix_achat_ht = p.pa,
    prod.prix_vente_base_ht = p.pv,
    prod.temps_pose_heures = p.pose_h,
    prod.taux_horaire_pose = p.tx_h,
    prod.coef_uw_therm = p.uw,
    prod.source_catalogue = p.src_cat,
    prod.source_fichier = '2-Referentiels-Ateliers-Michel.xlsx',
    prod.source_onglet = 'Grille_Tarifs_Fournisseurs',
    prod.source_ligne = p.ligne
MERGE (cat:Categorie {nom: p.cat})
MERGE (f:Fournisseur {nom: p.fourn})
MERGE (prod)-[:APPARTIENT_A {source_fichier: '2-Referentiels-Ateliers-Michel.xlsx', source_onglet: 'Grille_Tarifs_Fournisseurs', source_ligne: p.ligne}]->(cat)
MERGE (prod)-[:FOURNI_PAR {source_fichier: '2-Referentiels-Ateliers-Michel.xlsx', source_onglet: 'Grille_Tarifs_Fournisseurs', source_ligne: p.ligne}]->(f);

// ============================================================================
// REGLES <-> CATEGORIES, ALIAS, CHANTIERS & ANOMALIES
// ============================================================================

// 1. Relier les règles RGE/TVA aux catégories de produits (S_APPLIQUE_A)
MATCH (r:RegleRGE_TVA {code_regle: 'RGE-FEN-01'}), (c:Categorie)
WHERE c.nom IN ['Fenêtres Alu', 'Fenêtres PVC', 'Fenêtres Bois']
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'RGE-BAIE-02'}), (c:Categorie {nom: 'Baies Vitrées'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'RGE-PORTE-03'}), (c:Categorie {nom: 'Portes d entrée'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'RGE-VOLET-04'}), (c:Categorie {nom: 'Volets Roulants'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'TVA-NEUF-AGENC-06'}), (c:Categorie {nom: 'Agencement sur mesure'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

// 2. Normalisation : ajouter les alias produits sur le catalogue
MATCH (p:ProduitCatalogue {ref_produit: 'KL-FEN-ALU-01'}) SET p.alias = ['FEN-ALU', 'FEN ALU'];
MATCH (p:ProduitCatalogue {ref_produit: 'KL-BAIE-ALU-02'}) SET p.alias = ['BAIE-ALU-240', 'BAIE ALU 240'];
MATCH (p:ProduitCatalogue {ref_produit: 'PVC-FEN-CONF-04'}) SET p.alias = ['FENPVC2V', 'FEN PVC 2V', 'FEN-PVC-2V'];
MATCH (p:ProduitCatalogue {ref_produit: 'PVC-PORTE-FEN-05'}) SET p.alias = ['PF-PVC'];
MATCH (p:ProduitCatalogue {ref_produit: 'BOIS-FEN-CHENE-06'}) SET p.alias = ['FEN-BOIS-2V'];
MATCH (p:ProduitCatalogue {ref_produit: 'VR-ELEC-SOMFY-09'}) SET p.alias = ['VR-ELEC'];

// 3. Clients et Chantiers (note_01.txt à note_04.txt)
UNWIND [
  {client: 'M. et Mme Gaudin', id_ch: 'CHNT-GAUDIN-01', adresse: null, annee: 1978, etage: 0, ascenseur: false, desc: 'Maison 1978, baie 240 alu RAL 7016 + dépose, fenêtre PVC 2v, 3 VR Somfy, accès jardin étroit', poseurs: 2, budget: null, alerte: '2 poseurs requis + majoration accès/dépose', src: 'note_01.txt'},
  {client: 'Mme Pasquier', id_ch: 'CHNT-PASQUIER-02', adresse: null, annee: null, etage: 3, ascenseur: false, desc: 'Appartement 3e étage sans ascenseur, 4 fenêtres PVC 2v dont 1 cintrée hors catalogue (chiffrage spécial KPRO)', poseurs: 1, budget: 6000.0, alerte: '3e étage sans ascenseur (+15% pose) + fenêtre cintrée hors catalogue', src: 'note_02.txt'},
  {client: 'SCI Les Tilleuls', id_ch: 'CHNT-TILLEULS-03', adresse: null, annee: null, etage: null, ascenseur: null, desc: '6 logements + 1 local commercial RDC (facturation en 2 fois), contact syndic manquant', poseurs: 2, budget: null, alerte: 'TVA 20% sur local commercial RDC + contact syndic manquant', src: 'note_03.txt'},
  {client: 'M. Rouxel', id_ch: 'CHNT-ROUXEL-04', adresse: null, annee: null, etage: null, ascenseur: null, desc: 'Porte d entrée alu gris, conservation volets battants bois, cuisine reportée', poseurs: 1, budget: null, alerte: 'Cuisine reportée + vérifier forfait pose sur DV31', src: 'note_04.txt'}
] AS c
MERGE (cl:Client {nom: c.client})
SET cl.source_fichier = c.src
MERGE (ch:Chantier {id_chantier: c.id_ch})
SET ch.adresse = c.adresse,
    ch.annee_construction = c.annee,
    ch.etage = c.etage,
    ch.ascenseur = c.ascenseur,
    ch.description = c.desc,
    ch.nb_poseurs_requis = c.poseurs,
    ch.budget_max_ht = c.budget,
    ch.alerte_metier = c.alerte,
    ch.source_fichier = c.src
MERGE (cl)-[:POSSEDE {source_fichier: c.src}]->(ch);

// 4. Devis en anomalie (attestation TVA manquante, pose oubliée)
UNWIND [
  {num: 'D2026-099', client: 'Mme Bertrand-Lemoine', montant: 14865.0, tva: 5.5, att: false, anom: 'TVA 5,5% appliquée malgré Attestation TVA réduite NON FOURNIE', src: 'devis_Pasquier_3.pdf'},
  {num: 'D98', client: 'M. Le Goff', montant: 7740.0, tva: 5.5, att: false, anom: 'TVA 5,5% appliquée malgré Attestation TVA réduite NON FOURNIE', src: 'devis_Saint-Sylvain_4.pdf'},
  {num: 'DV31', client: 'M. Rouxel', montant: 17055.0, tva: 10.0, att: true, anom: 'Forfait pose oublié (Pose incluse ?)', src: 'devis_Tilleuls_2.pdf'}
] AS d
MERGE (cl:Client {nom: d.client})
ON CREATE SET cl.source_fichier = d.src
MERGE (dev:Devis {num_devis: d.num})
SET dev.montant_ht = d.montant,
    dev.taux_tva = d.tva,
    dev.attestation_tva_fournie = d.att,
    dev.anomalie = d.anom,
    dev.source_fichier = d.src
MERGE (cl)-[:A_RECU_DEVIS {source_fichier: d.src}]->(dev);

// 5. Factures fournisseurs en anomalie (avoirs et écarts de prix)
UNWIND [
  {num: 'FA5369', fourn: 'MENUIZ OUEST', ref_alias: 'BAIE-ALU-240', pu: null, anom: 'Mention voir avoir sur facture', src: 'FA5369.pdf'},
  {num: 'FA9615', fourn: 'FENETRALU SAS', ref_alias: 'FEN-ALU', pu: null, anom: 'Mention voir avoir sur facture', src: 'FA9615.pdf'},
  {num: 'F-1123', fourn: 'MENUIZ OUEST', ref_alias: 'BAIE-ALU-240', pu: 1548.72, anom: 'Écart de prix unitaire BAIE ALU 240 (1548.72€ vs 1502.35€ sur F-9694)', src: 'F-1123.pdf'},
  {num: 'F-9694', fourn: 'MENUIZ OUEST', ref_alias: 'BAIE-ALU-240', pu: 1502.35, anom: 'Écart de prix unitaire BAIE ALU 240 (1502.35€ vs 1548.72€ sur F-1123)', src: 'F-9694.pdf'}
] AS fac
MERGE (f:Fournisseur {nom: fac.fourn})
SET f.accord_cadre_reference = false
MERGE (ff:FactureFournisseur {num_facture: fac.num})
SET ff.alias_produit = fac.ref_alias,
    ff.prix_unitaire_ht = fac.pu,
    ff.anomalie = fac.anom,
    ff.source_fichier = fac.src
MERGE (f)-[:A_EMIS {source_fichier: fac.src}]->(ff);

// 6. Liaisons transversales (Règles, Produits catalogue, Devis <-> Chantiers)
MATCH (r:RegleRGE_TVA {code_regle: 'MAJ-CHNT-DEPOSE-07'}), (c:Chantier {id_chantier: 'CHNT-GAUDIN-01'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'MAJ-CHNT-ACCES-08'}), (c:Chantier {id_chantier: 'CHNT-PASQUIER-02'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (r:RegleRGE_TVA {code_regle: 'TVA-NEUF-AGENC-06'}), (c:Chantier {id_chantier: 'CHNT-TILLEULS-03'})
MERGE (r)-[:S_APPLIQUE_A]->(c);

MATCH (c:Chantier {id_chantier: 'CHNT-GAUDIN-01'}), (p:ProduitCatalogue)
WHERE p.ref_produit IN ['KL-BAIE-ALU-02', 'PVC-FEN-CONF-04', 'VR-ELEC-SOMFY-09']
MERGE (c)-[:PREVOIT_PRODUIT]->(p);

MATCH (c:Chantier {id_chantier: 'CHNT-PASQUIER-02'}), (p:ProduitCatalogue {ref_produit: 'PVC-FEN-CONF-04'})
MERGE (c)-[:PREVOIT_PRODUIT]->(p);

// Note 03 : 12 fen alu 1v non rattachées à KL-FEN-ALU-01 (2 vantaux) — pas d'équivalent exact au catalogue
MATCH (c:Chantier {id_chantier: 'CHNT-TILLEULS-03'}), (p:ProduitCatalogue {ref_produit: 'PVC-PORTE-FEN-05'})
MERGE (c)-[:PREVOIT_PRODUIT {quantite: 6, note: '6 PE = 6 portes-fenêtres (note_03.txt)'}]->(p);

MATCH (c:Chantier {id_chantier: 'CHNT-ROUXEL-04'}), (p:ProduitCatalogue {ref_produit: 'KL-PORTE-ALU-03'})
MERGE (c)-[:PREVOIT_PRODUIT]->(p);

MATCH (d:Devis {num_devis: 'DV31'}), (c:Chantier {id_chantier: 'CHNT-ROUXEL-04'})
MERGE (d)-[:CHIFFRE]->(c);