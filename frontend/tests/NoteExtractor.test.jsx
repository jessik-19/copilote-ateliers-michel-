import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Quote from '../src/pages/Quote.jsx'
import { buildFormFromExtraction } from '../src/utils/noteExtraction.js'
import { countCalls, mockApi } from './helpers.js'

const EXTRACT_PATH = '/notes/extract'
const PREVIEW_PATH = '/quotes/preview'

// Fiche incomplète : étage et usage absents de la note, une ligne hors catalogue.
const PARTIAL_EXTRACTION = {
  statut: 'a_valider',
  fiche: {
    client: 'Pasquier',
    age_logement_ans: null,
    usage: 'mixte',
    etage: 3,
    ascenseur: false,
    hyper_centre: null,
    ville_chantier: null,
    date_visite: null,
    lignes: [
      {
        ref_produit: 'PVC-FEN-CONF-04',
        quantite: 3,
        depose_totale: null,
        description: '3 fenêtres pvc 2v',
      },
      { ref_produit: null, quantite: 1, depose_totale: null, description: '1 fenêtre cintrée' },
    ],
    informations_manquantes: ['Âge du logement'],
    remarques: 'Budget maximum annoncé : 6000 €.',
  },
  pret: false,
  requete: null,
  bloquants: ['Âge du logement absent de la note.'],
  a_confirmer: [],
  lignes_exclues: ['1 fenêtre cintrée : hors catalogue.'],
}

// Fiche complète : la requête peut partir telle quelle vers le pré-devis.
const READY_EXTRACTION = {
  ...PARTIAL_EXTRACTION,
  fiche: { ...PARTIAL_EXTRACTION.fiche, client: 'Gaudin', informations_manquantes: [] },
  pret: true,
  requete: {
    chantier: {
      client: 'Gaudin',
      age_logement_ans: 48,
      usage: 'logement',
      etage: 0,
      ascenseur: false,
      hyper_centre: false,
    },
    lignes: [{ ref_produit: 'KL-BAIE-ALU-02', quantite: 1, depose_totale: true }],
  },
  bloquants: [],
  a_confirmer: ['Étage : rez-de-chaussée retenu par défaut.'],
  lignes_exclues: [],
}

describe('conversion de la note en formulaire', () => {
  it('laisse vides les valeurs absentes ou hors catalogue', () => {
    const { site, lines } = buildFormFromExtraction(PARTIAL_EXTRACTION)
    expect(site).toEqual({
      client: 'Pasquier',
      housingAge: '',
      usage: '',
      floor: '3',
      hasElevator: false,
      isCityCenter: false,
    })
    expect(lines.map((line) => line.productRef)).toEqual(['PVC-FEN-CONF-04', ''])
    expect(lines[1].noteText).toBe('1 fenêtre cintrée')
  })

  it('reprend la requête quand la fiche est prête', () => {
    const { site, lines } = buildFormFromExtraction(READY_EXTRACTION)
    expect(site.housingAge).toBe('48')
    expect(site.usage).toBe('logement')
    expect(lines).toEqual([
      { productRef: 'KL-BAIE-ALU-02', quantity: '1', fullRemoval: true, noteText: '' },
    ])
  })
})

describe('pré-devis à partir d’une note', () => {
  it("remplit la fiche et liste ce qu'il reste à compléter", async () => {
    const fetchMock = mockApi({ [EXTRACT_PATH]: { body: PARTIAL_EXTRACTION } })
    const user = userEvent.setup()
    render(<Quote />)
    const submit = screen.getByRole('button', { name: 'Transformer en fiche' })
    expect(submit).toBeDisabled()

    await user.click(screen.getByRole('button', { name: 'Pasquier, 3e étage' }))
    expect(screen.getByLabelText('Note de visite').value).toMatch(/^Pasquier - appart 3e étage/)
    await user.click(submit)

    expect(await screen.findByText('Âge du logement absent de la note.')).toBeInTheDocument()
    expect(screen.getByText('1 fenêtre cintrée : hors catalogue.')).toBeInTheDocument()
    expect(screen.getByText(/Budget maximum annoncé/)).toBeInTheDocument()
    expect(screen.getByLabelText('Client')).toHaveValue('Pasquier')
    expect(screen.getByLabelText('Âge du logement (années)')).toHaveValue(null)
    expect(screen.getByLabelText('Usage')).toHaveValue('')
    expect(screen.getAllByLabelText('Produit').map((select) => select.value)).toEqual([
      'PVC-FEN-CONF-04',
      '',
    ])
    expect(screen.getByText('Lu dans la note : « 1 fenêtre cintrée »')).toBeInTheDocument()

    const [, options] = fetchMock.mock.calls.find(([url]) => url.endsWith(EXTRACT_PATH))
    expect(JSON.parse(options.body).note).toMatch(/^Pasquier/)
  })

  it('chiffre la fiche prête sans rien recalculer côté navigateur', async () => {
    const fetchMock = mockApi({
      [EXTRACT_PATH]: { body: READY_EXTRACTION },
      [PREVIEW_PATH]: {
        status: 422,
        body: { error: { code: 'INVALID_INPUT', message: 'Test.' } },
      },
    })
    const user = userEvent.setup()
    render(<Quote />)
    await user.type(screen.getByLabelText('Note de visite'), 'visite Gaudin')
    await user.click(screen.getByRole('button', { name: 'Transformer en fiche' }))
    const confirmation = await screen.findByText('Étage : rez-de-chaussée retenu par défaut.')
    expect(confirmation).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Calculer le pré-devis' }))
    await screen.findByText('Test.')
    expect(countCalls(fetchMock, PREVIEW_PATH)).toBe(1)
    const [, options] = fetchMock.mock.calls.find(([url]) => url.endsWith(PREVIEW_PATH))
    expect(JSON.parse(options.body)).toEqual(READY_EXTRACTION.requete)
  })

  it("affiche l'erreur de l'API si la lecture de notes est coupée", async () => {
    mockApi({
      [EXTRACT_PATH]: {
        status: 503,
        body: { error: { code: 'EXTRACTION_DISABLED', message: 'Extraction désactivée.' } },
      },
    })
    const user = userEvent.setup()
    render(<Quote />)
    await user.type(screen.getByLabelText('Note de visite'), 'visite Gaudin')
    await user.click(screen.getByRole('button', { name: 'Transformer en fiche' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Extraction désactivée.')
  })
})
