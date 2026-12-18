import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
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
  // Les semaines dépendent du jour : on fixe la date au jeudi 17 décembre 2026 (semaine 51).
  beforeAll(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date(2026, 11, 17, 9))
  })
  afterAll(() => {
    vi.useRealTimers()
  })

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

  it("part de la semaine en cours, écrite en dates, et indique qu'aucune pose n'est prévue", async () => {
    const fetchMock = mockApi({
      '/morning-brief': { body: BRIEF },
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    expect(screen.getByText('Du lundi 14 déc. au vendredi 18 déc. 2026')).toBeInTheDocument()
    expect(screen.getByText('S51 · semaine en cours')).toBeInTheDocument()
    await clickGenerate()
    const heading = await screen.findByRole('heading', {
      name: 'Chantiers du lundi 14 déc. au vendredi 18 déc. 2026',
    })
    expect(heading).toBeInTheDocument()
    expect(screen.getByText('Aucune pose prévue cette semaine.')).toBeInTheDocument()
    expect(getBriefUrls(fetchMock)[0].searchParams.get('semaine')).toBe('S51')
  })

  it('recule de semaine avec la flèche, régénère le brief et liste ses chantiers', async () => {
    const fetchMock = mockApi({
      '/morning-brief': [
        { body: BRIEF },
        { body: { ...BRIEF, semaine: 'S50' } },
        { body: { ...BRIEF, semaine: 'S49', chantiers: SITES } },
      ],
      '/kpis': { body: { origine: 'sql' } },
    })
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await clickGenerate()
    await screen.findByText(BRIEF.resume)
    const previousWeek = screen.getByRole('button', { name: 'Semaine précédente' })
    await userEvent.click(previousWeek)
    await screen.findByRole('heading', { name: /Chantiers du lundi 7 déc\./ })
    await userEvent.click(previousWeek)
    const heading = await screen.findByRole('heading', {
      name: 'Chantiers du lundi 30 nov. au vendredi 4 déc. 2026',
    })
    expect(heading).toBeInTheDocument()
    expect(screen.getByText('Baie coulissante alu 240 · Mme Pasquier')).toBeInTheDocument()
    expect(screen.getByText('Beaucouzé · Kevin + Théo · 16 h prévues')).toBeInTheDocument()
    expect(screen.getByText('Angers · Bruno')).toBeInTheDocument()
    expect(getBriefUrls(fetchMock).at(-1).searchParams.get('semaine')).toBe('S49')
  })

  it('revient à la semaine en cours en un clic', async () => {
    mockApi({})
    render(<MorningBrief />, { wrapper: MemoryRouter })
    await userEvent.click(screen.getByRole('button', { name: 'Semaine suivante' }))
    expect(screen.getByText('S52')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Revenir à la semaine en cours' }))
    expect(screen.getByText('S51 · semaine en cours')).toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Revenir à la semaine en cours' }),
    ).not.toBeInTheDocument()
  })
})
