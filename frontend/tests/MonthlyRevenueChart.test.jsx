import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import MonthlyRevenueChart from '../src/components/MonthlyRevenueChart.jsx'
import { SERVER_ERROR, mockApi, normalizeSpaces } from './helpers.js'

const MONTHLY = [
  { mois: '2026-09', signe_ht: 0, en_attente_ht: 0 },
  { mois: '2026-10', signe_ht: 12000, en_attente_ht: 8000 },
  { mois: '2026-11', signe_ht: 9000, en_attente_ht: 15000 },
]

describe('graphique du chiffre d’affaires par mois', () => {
  it('affiche un total par mois et le tableau des montants', async () => {
    const fetchMock = mockApi({ '/kpis/monthly': { body: MONTHLY } })
    render(<MonthlyRevenueChart period="" client="M. Hamon" />)
    const table = await screen.findByRole('table', { name: 'Montants des devis par mois' })
    const novemberRow = within(table).getByRole('row', { name: /novembre 2026/ })
    const cells = within(novemberRow)
      .getAllByRole('cell')
      .map((cell) => normalizeSpaces(cell.textContent))
    expect(cells).toEqual(['9 000 €', '15 000 €'])
    expect(screen.getByText('20 k€')).toBeInTheDocument()
    expect(screen.getByText('24 k€')).toBeInTheDocument()
    expect(new URL(fetchMock.mock.calls[0][0]).searchParams.get('client')).toBe('M. Hamon')
  })

  it('estompe les mois hors de la période choisie', async () => {
    mockApi({ '/kpis/monthly': { body: MONTHLY } })
    const { container } = render(<MonthlyRevenueChart period="2026-11" client="" />)
    await screen.findByRole('table')
    const outsideMonths = container.querySelectorAll('.revenue-month.is-outside')
    expect(outsideMonths).toHaveLength(2)
  })

  it('propose de réessayer si les montants sont indisponibles', async () => {
    mockApi({ '/kpis/monthly': SERVER_ERROR })
    render(<MonthlyRevenueChart period="" client="" />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Les devis sont indisponibles.')
  })
})
