// Produits proposés dans le formulaire de pré-devis.
// Copie des références et désignations de data/raw/referentiels-ateliers-michel.xlsx,
// car l'API n'a pas encore de route qui liste les produits.
// Aucun prix ici : ils viennent uniquement de POST /quotes/preview.
export const PRODUCTS = [
  {
    ref: 'KL-FEN-ALU-01',
    category: 'Fenêtres Alu',
    name: 'Fenêtre 2 vantaux ouvrant caché KL-AIR',
  },
  {
    ref: 'KL-BAIE-ALU-02',
    category: 'Baies Vitrées',
    name: 'Baie coulissante 2 vantaux alu à rupture thermique',
  },
  {
    ref: 'KL-PORTE-ALU-03',
    category: 'Portes d\'entrée',
    name: 'Porte d\'entrée monobloc alu 72mm modèle Graphik',
  },
  {
    ref: 'PVC-FEN-CONF-04',
    category: 'Fenêtres PVC',
    name: 'Fenêtre PVC 2 vantaux profil Elegant ThermoFibra',
  },
  {
    ref: 'PVC-PORTE-FEN-05',
    category: 'Fenêtres PVC',
    name: 'Porte-fenêtre PVC 2 vantaux avec soubassement',
  },
  {
    ref: 'BOIS-FEN-CHENE-06',
    category: 'Fenêtres Bois',
    name: 'Fenêtre bois Chêne de France à l\'ancienne gueule-de-loup',
  },
  {
    ref: 'BOIS-PORTE-MASSIF-07',
    category: 'Portes d\'entrée',
    name: 'Porte d\'entrée Chêne massif fermette isolée RGE',
  },
  {
    ref: 'VR-SOLAIRE-BUB-08',
    category: 'Volets Roulants',
    name: 'Volet roulant solaire ID4 autonome alu extrudé',
  },
  {
    ref: 'VR-ELEC-SOMFY-09',
    category: 'Volets Roulants',
    name: 'Volet roulant motorisé radio io caisson bloc-baie',
  },
  {
    ref: 'AGENC-DRESSING-10',
    category: 'Agencement sur mesure',
    name: 'Dressing sur mesure mélaminé Egger 19mm avec penderie',
  },
  {
    ref: 'AGENC-BIBLIO-12',
    category: 'Agencement sur mesure',
    name: 'Bibliothèque murale sur mesure chêne plaqué et LED intégrées',
  },
  {
    ref: 'BOIS-FEN-MELEZE-13',
    category: 'Fenêtres Bois',
    name: 'Fenêtre bois Mélèze ouvrant 68mm double vitrage gaz argon',
  },
  {
    ref: 'KL-BAIE-GALAND-14',
    category: 'Baies Vitrées',
    name: 'Baie alu à galandage 1 vantail KL-AIR (refoulement cloison)',
  },
  {
    ref: 'PVC-OSCILLO-015',
    category: 'Fenêtres PVC',
    name: 'Fenêtre 1 vantail oscillo-battant PVC profil ThermoFibra',
  },
]
