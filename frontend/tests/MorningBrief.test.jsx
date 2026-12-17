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
  semaine: 'S51',
  chantiers: [],
}
const SITES = [
  {
    jour: 'mardi',
    equipe: 'Bruno',
    client: 'Mme Pasquier',
    adresse: "Saint-Barthélemy-d'Anjou",
    ouvrage: 'Baie coulissante alu 240',
    heures_prevues: 6,
  },
  {
    jour: 'vendredi',
    equipe: 'Kevin + Théo',
    client: 'SCI Les Tilleuls',
    adresse: 'Beaucouzé',
    ouvrage: 'Fenêtre PVC 2 vantaux',
    heures_prevues: 16,
  },
  {
    jour: 'vendredi',
    equipe: 'Bruno',
    client: 'M. Hamon',
    adresse: 'Angers',
    ouvrage: 'Porte d’entrée alu',
    heures_prevues: null,
  },
]
const SAMPLE_NOTICE = /Chiffres d’exemple/

function getBriefUrls(fetchMock) {
  return fetchMock.mock.calls
    .map(([url]) => new URL(url))
    .filter((url) => url.pathname === '/morning-brief')
}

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

  it("indique qu'aucune pose n'est prévue dans la semaine en cours", async () => {
    const fetchMock = mockApi({
      '/morning-brief': { body: BRIEF },
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    const heading = await screen.findByRole('heading', { name: 'Chantiers de la semaine S51' })
    expect(heading).toBeInTheDocument()
    expect(screen.getByText('Aucune pose prévue cette semaine.')).toBeInTheDocument()
    const briefUrl = getBriefUrls(fetchMock)[0]
    expect(briefUrl.searchParams.has('semaine')).toBe(false)
  })

  it('régénère le brief pour la semaine choisie et liste ses chantiers', async () => {
    const fetchMock = mockApi({
      '/morning-brief': [{ body: BRIEF }, { body: { ...BRIEF, semaine: 'S49', chantiers: SITES } }],
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    await screen.findByText(BRIEF.resume)
    await userEvent.selectOptions(screen.getByLabelText('Semaine des chantiers'), 'S49')
    const heading = await screen.findByRole('heading', { name: 'Chantiers de la semaine S49' })
    expect(heading).toBeInTheDocument()
    expect(screen.getByText('Baie coulissante alu 240 · Mme Pasquier')).toBeInTheDocument()
    expect(screen.getByText('Beaucouzé · Kevin + Théo · 16 h prévues')).toBeInTheDocument()
    expect(screen.getByText('Angers · Bruno')).toBeInTheDocument()
    const lastUrl = getBriefUrls(fetchMock).at(-1)
    expect(lastUrl.searchParams.get('semaine')).toBe('S49')
  })
})
