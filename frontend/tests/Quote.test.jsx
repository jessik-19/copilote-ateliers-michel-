import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Quote from '../src/pages/Quote.jsx'
import { PRODUCTS } from '../src/data/products.js'
import { mockApi, normalizeSpaces } from './helpers.js'

const PREVIEW_PATH = '/quotes/preview'
const MENTION = 'Pose de baies vitrées performantes'

const QUOTE_LINE = {
  ref_produit: 'KL-BAIE-ALU-02',
  designation: 'Baie coulissante 2 vantaux alu à rupture thermique',
  quantite: 1,
  fourniture_ht: 1470,
  heures_pose: 5.63,
  majoration_pose_pct: 25,
  pose_ht: 309.38,
  total_ht: 1779.38,
  taux_tva_pct: 5.5,
  montant_tva: 97.87,
  total_ttc: 1877.25,
  sources: [{ code: 'RGE-BAIE-02', libelle: 'Eligibilité RGE', reference: 'Arrêté' }],
  mentions_obligatoires: [MENTION],
}
// Les totaux ne sont volontairement pas la somme des lignes :
// le front doit afficher ceux de l'API, sans rien recalculer.
const QUOTE = {
  statut: 'a_valider',
  client: 'M. et Mme Gaudin',
  lignes: [QUOTE_LINE],
  total_ht: 1000.01,
  total_tva: 55.02,
  total_ttc: 1055.03,
  avertissements: [],
  hypotheses: ['Logement de 2 ans ou plus.'],
}

const button = (name) => screen.getByRole('button', { name })
const calculate = (user) => user.click(button('Calculer le pré-devis'))

function setup(reply = { body: QUOTE }) {
  const fetchMock = mockApi({ [PREVIEW_PATH]: reply })
  render(<Quote />)
  return { fetchMock, user: userEvent.setup() }
}

async function fillForm(user) {
  await user.type(screen.getByLabelText('Client'), '  M. et Mme Gaudin ')
  await user.type(screen.getByLabelText('Âge du logement (années)'), '48')
  await user.selectOptions(screen.getByLabelText('Produit'), 'KL-BAIE-ALU-02')
}

describe('formulaire du pré-devis', () => {
  it('propose tous les produits du référentiel', () => {
    setup()
    const options = within(screen.getByLabelText('Produit')).getAllByRole('option')
    expect(options).toHaveLength(PRODUCTS.length + 1)
  })

  it.each([
    ['aucun champ rempli', async () => {}],
    [
      'un client composé uniquement d’espaces',
      async (user) => {
        await fillForm(user)
        await user.clear(screen.getByLabelText('Client'))
        await user.type(screen.getByLabelText('Client'), '   ')
      },
    ],
    [
      'une quantité à 0',
      async (user) => {
        await fillForm(user)
        await user.clear(screen.getByLabelText('Quantité'))
        await user.type(screen.getByLabelText('Quantité'), '0')
      },
    ],
    [
      'un âge absent',
      async (user) => {
        await fillForm(user)
        await user.clear(screen.getByLabelText('Âge du logement (années)'))
      },
    ],
  ])("n'appelle pas l'API avec %s", async (_, prepare) => {
    const { fetchMock, user } = setup()
    await prepare(user)
    await calculate(user)
    expect(fetchMock).not.toHaveBeenCalled()
    expect(screen.queryByText('Total TTC')).not.toBeInTheDocument()
  })

  it("envoie à l'API les champs prévus par le contrat", async () => {
    const { fetchMock, user } = setup()
    await fillForm(user)
    await user.click(screen.getByLabelText('Dépose totale de l’ancien dormant'))
    await calculate(user)
    await screen.findByRole('article')
    const [url, options] = fetchMock.mock.calls[0]
    expect(url).toBe(`http://api.test${PREVIEW_PATH}`)
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body)).toEqual({
      chantier: {
        client: 'M. et Mme Gaudin',
        age_logement_ans: 48,
        usage: 'logement',
        etage: 0,
        ascenseur: false,
        hyper_centre: false,
      },
      lignes: [{ ref_produit: 'KL-BAIE-ALU-02', quantite: 1, depose_totale: true }],
    })
  })

  it('ajoute et retire des produits, en gardant toujours une ligne', async () => {
    const { user } = setup()
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
    await user.click(button('Ajouter un produit'))
    expect(screen.getAllByLabelText('Produit')).toHaveLength(2)
    await user.click(screen.getAllByRole('button', { name: 'Retirer' })[0])
    expect(screen.getAllByLabelText('Produit')).toHaveLength(1)
    expect(screen.queryByRole('button', { name: 'Retirer' })).not.toBeInTheDocument()
  })
})

describe('aperçu du pré-devis', () => {
  async function showPreview(reply) {
    const context = setup(reply)
    await fillForm(context.user)
    await calculate(context.user)
    return { ...context, preview: await screen.findByRole('article') }
  }

  it("affiche les totaux de l'API sans les recalculer", async () => {
    const { preview } = await showPreview()
    const text = normalizeSpaces(preview.textContent)
    expect(text).toContain('Total HT1 000,01 €')
    expect(text).toContain('TVA55,02 €')
    expect(text).toContain('Total TTC1 055,03 €')
    expect(text).toContain('majorée de 25 %')
  })

  it("bloque l'impression tant que Bruno n'a pas validé", async () => {
    const print = vi.fn()
    vi.stubGlobal('print', print)
    const { fetchMock, user } = await showPreview()
    expect(screen.getByText('Brouillon à valider par Bruno')).toBeInTheDocument()
    expect(button('Imprimer')).toBeDisabled()

    await user.click(button('Valider'))
    expect(screen.getByText('Validé par Bruno')).toBeInTheDocument()
    await user.click(button('Imprimer'))
    expect(print).toHaveBeenCalledOnce()
    // Valider et imprimer n'envoient rien : seul le calcul a appelé l'API.
    expect(fetchMock).toHaveBeenCalledOnce()
  })

  it("efface l'aperçu et la validation quand le formulaire change", async () => {
    const { user } = await showPreview()
    await user.click(button('Valider'))
    await user.type(screen.getByLabelText('Quantité'), '2')
    expect(screen.queryByRole('article')).not.toBeInTheDocument()
    await calculate(user)
    await screen.findByRole('article')
    expect(screen.getByText('Brouillon à valider par Bruno')).toBeInTheDocument()
  })

  it("affiche les avertissements de l'API, sans les imprimer", async () => {
    await showPreview({ body: { ...QUOTE, avertissements: ['Accord Millet expiré.'] } })
    expect(screen.getByText('Accord Millet expiré.').closest('.no-print')).not.toBeNull()
  })

  it("n'affiche qu'une fois une mention commune à plusieurs lignes", async () => {
    await showPreview({ body: { ...QUOTE, lignes: [QUOTE_LINE, QUOTE_LINE] } })
    expect(screen.getAllByText(MENTION)).toHaveLength(1)
  })

  it("n'affiche aucun montant si le produit est inconnu de l'API", async () => {
    const { user } = setup({
      status: 422,
      body: { error: { code: 'UNKNOWN_PRODUCT', message: 'Produit inconnu : XX-01' } },
    })
    await fillForm(user)
    await calculate(user)
    expect(await screen.findByRole('alert')).toHaveTextContent('Produit inconnu : XX-01')
    expect(screen.queryByText('Total TTC')).not.toBeInTheDocument()
  })
})
