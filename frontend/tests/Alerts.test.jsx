import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Alerts from '../src/pages/Alerts.jsx'
import { SERVER_ERROR, mockApi, normalizeSpaces } from './helpers.js'

const ALERTS = {
  date_reference: '2026-12-16',
  alertes: [
    {
      type: 'accord_expire',
      niveau: 'critique',
      message: 'Accord Millet expiré.',
      objet: 'Millet',
      echeance: '2026-06-30',
      source: { code: 'Accords_Fournisseurs', libelle: 'Accords fournisseurs' },
      montant_ht: null,
      nb_relances: null,
    },
    {
      type: 'devis_sans_reponse',
      niveau: 'attention',
      message: 'Devis D2026-015 sans réponse.',
      objet: 'D2026-015',
      echeance: '2026-01-06',
      source: { code: 'D2026-015', libelle: 'Suivi des devis' },
      montant_ht: 18240,
      nb_relances: 0,
    },
  ],
}

describe('page Alertes', () => {
  it("affiche le niveau, la date et la source de chaque alerte", async () => {
    mockApi({ '/alerts': { body: ALERTS } })
    render(<Alerts />)
    const items = await screen.findAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(items[0]).toHaveTextContent('Critique')
    expect(items[0]).toHaveTextContent('Fin de l’accord : 30 juin 2026 · Source : Accords fournisseurs')
    expect(items[1]).toHaveTextContent('À relancer')
    expect(normalizeSpaces(items[1].textContent)).toContain(
      '18 240,00 € HT · Devis envoyé le : 6 janvier 2026 · jamais relancé · Source : Suivi des devis',
    )
  })

  it('compte les relances déjà faites sur un devis', async () => {
    const quoteAlert = { ...ALERTS.alertes[1], nb_relances: 2 }
    mockApi({ '/alerts': { body: { ...ALERTS, alertes: [quoteAlert] } } })
    render(<Alerts />)
    expect(await screen.findByRole('listitem')).toHaveTextContent('2 relances')
  })

  it("n'affiche pas de date quand l'alerte n'en a pas", async () => {
    mockApi({
      '/alerts': { body: { ...ALERTS, alertes: [{ ...ALERTS.alertes[0], echeance: null }] } },
    })
    render(<Alerts />)
    expect(await screen.findByRole('listitem')).not.toHaveTextContent('Fin de l’accord')
  })

  it("indique qu'il n'y a aucune alerte", async () => {
    mockApi({ '/alerts': { body: { ...ALERTS, alertes: [] } } })
    render(<Alerts />)
    expect(await screen.findByText('Aucune alerte aujourd’hui.')).toBeInTheDocument()
  })

  it('place les accords avant les devis et filtre par type', async () => {
    const [agreement, quote] = ALERTS.alertes
    const endingSoon = {
      ...agreement,
      type: 'accord_expire_bientot',
      niveau: 'attention',
      message: 'Accord K-Line : fin dans 15 jours.',
      objet: 'K-Line',
    }
    mockApi({ '/alerts': { body: { ...ALERTS, alertes: [agreement, quote, endingSoon] } } })
    render(<Alerts />)
    const items = await screen.findAllByRole('listitem')
    expect(items[0]).toHaveTextContent('Accord Millet')
    expect(items[1]).toHaveTextContent('Accord K-Line')
    expect(items[2]).toHaveTextContent('D2026-015')

    await userEvent.click(screen.getByRole('button', { name: 'Devis sans réponse (1)' }))
    expect(screen.getAllByRole('listitem')).toHaveLength(1)
    await userEvent.click(screen.getByRole('button', { name: 'Accords fournisseurs (2)' }))
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
  })

  it('affiche 10 alertes, puis toutes à la demande', async () => {
    const quotes = Array.from({ length: 12 }, (_, index) => ({
      ...ALERTS.alertes[1],
      objet: `D${index}`,
    }))
    mockApi({ '/alerts': { body: { ...ALERTS, alertes: quotes } } })
    render(<Alerts />)
    expect(await screen.findAllByRole('listitem')).toHaveLength(10)
    await userEvent.click(screen.getByRole('button', { name: 'Afficher les 12 alertes' }))
    expect(screen.getAllByRole('listitem')).toHaveLength(12)
    await userEvent.click(screen.getByRole('button', { name: 'Réduire la liste' }))
    expect(screen.getAllByRole('listitem')).toHaveLength(10)
  })

  it("affiche le message d'erreur de l'API, puis les alertes après « Réessayer »", async () => {
    mockApi({ '/alerts': [SERVER_ERROR, { body: ALERTS }] })
    render(<Alerts />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Les devis sont indisponibles.')
    await userEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
    expect(await screen.findAllByRole('listitem')).toHaveLength(2)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
