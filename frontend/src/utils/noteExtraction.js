import { PRODUCTS } from '../data/products.js'

// Valeurs d'usage acceptées par POST /quotes/preview.
export const USAGES = ['logement', 'local_professionnel']

const KNOWN_REFS = new Set(PRODUCTS.map((product) => product.ref))

// Un nombre absent de la note reste un champ vide : Bruno le complète lui-même.
function toField(value) {
  return value == null ? '' : String(value)
}

// Convertit la réponse de POST /notes/extract en valeurs du formulaire de pré-devis.
// Si `pret` vaut true, on reprend la `requete` (déjà complète) ; sinon, la `fiche` lue par l'IA.
// Rien n'est inventé : une valeur absente ou hors catalogue laisse le champ vide.
export function buildFormFromExtraction(extraction) {
  const source = extraction.pret ? extraction.requete.chantier : extraction.fiche
  const site = {
    client: source.client ?? '',
    housingAge: toField(source.age_logement_ans),
    usage: USAGES.includes(source.usage) ? source.usage : '',
    floor: toField(source.etage),
    hasElevator: source.ascenseur ?? false,
    isCityCenter: source.hyper_centre ?? false,
  }

  const extractedLines = extraction.pret ? extraction.requete.lignes : extraction.fiche.lignes
  const lines = extractedLines.map((line) => ({
    productRef: KNOWN_REFS.has(line.ref_produit) ? line.ref_produit : '',
    quantity: toField(line.quantite),
    fullRemoval: line.depose_totale ?? false,
    noteText: line.description ?? '',
  }))
  return { site, lines }
}
