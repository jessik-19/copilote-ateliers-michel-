import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Alerts from '../src/pages/Alerts.jsx'
import { SERVER_ERROR, mockApi } from './helpers.js'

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
    },
    {
      type: 'devis_sans_reponse',
      niveau: 'attention',
      message: 'Devis D2026-015 sans réponse.',
      objet: 'D2026-015',
      echeance: '2026-01-06',
      source: { code: 'D2026-015', libelle: 'Suivi des devis' },
    },
  ],
}

describe('page Alertes', () => {
  it("affiche les alertes dans l'ordre de l'API, avec le niveau, la date et la source", async () => {
    mockApi({ '/alerts': { body: ALERTS } })
    render(<Alerts />)
    const items = await screen.findAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(items[0]).toHaveTextContent('Critique')
    expect(items[0]).toHaveTextContent('Fin de l’accord : 30 juin 2026 · Source : Accords fournisseurs')
    expect(items[1]).toHaveTextContent('À surveiller')
    expect(items[1]).toHaveTextContent('Devis envoyé le : 6 janvier 2026')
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

  it("affiche le message d'erreur de l'API, puis les alertes après « Réessayer »", async () => {
    mockApi({ '/alerts': [SERVER_ERROR, { body: ALERTS }] })
    render(<Alerts />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Les devis sont indisponibles.')
    await userEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
    expect(await screen.findAllByRole('listitem')).toHaveLength(2)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
