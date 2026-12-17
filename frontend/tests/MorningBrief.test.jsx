import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import MorningBrief from '../src/pages/MorningBrief.jsx'
import { SERVER_ERROR, countCalls, mockApi } from './helpers.js'

const BRIEF = {
  date: '2026-12-16',
  resume: '35 alertes, 30 devis en attente.',
  points: ['Taux de transformation : 44,8 %.', 'Accord Millet expiré.'],
  genere_par: 'regles',
}
const SAMPLE_NOTICE = /Chiffres d’exemple/

function clickGenerate() {
  return userEvent.click(screen.getByRole('button', { name: 'Générer le brief' }))
}

describe('page Brief du matin', () => {
  it("n'appelle pas l'API avant le clic", () => {
    const fetchMock = mockApi({})
    render(<MorningBrief />, { wrapper: MemoryRouter })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('affiche la date, le résumé et les points, puis se met à jour sur demande', async () => {
    const fetchMock = mockApi({
      '/morning-brief': [{ body: BRIEF }, { body: { ...BRIEF, resume: 'Nouveau résumé.' } }],
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    expect(await screen.findByText(BRIEF.resume)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: '16 décembre 2026' })).toBeInTheDocument()
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(screen.queryByText(SAMPLE_NOTICE)).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Actualiser le brief' }))
    expect(await screen.findByText('Nouveau résumé.')).toBeInTheDocument()
    expect(countCalls(fetchMock, '/morning-brief')).toBe(2)
  })

  it("prévient quand les chiffres sont des exemples", async () => {
    mockApi({ '/morning-brief': { body: BRIEF }, '/kpis': { body: { origine: 'mock' } } })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    expect(await screen.findByText(SAMPLE_NOTICE)).toBeInTheDocument()
  })

  it('affiche le brief même si /kpis échoue', async () => {
    mockApi({ '/morning-brief': { body: BRIEF }, '/kpis': SERVER_ERROR })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    expect(await screen.findByText(BRIEF.resume)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('propose de réessayer après une panne réseau', async () => {
    mockApi({
      '/morning-brief': [new TypeError('Failed to fetch'), { body: BRIEF }],
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    expect(await screen.findByRole('alert')).toHaveTextContent("Impossible de joindre l'API")
    await userEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
    expect(await screen.findByText(BRIEF.resume)).toBeInTheDocument()
  })
})
