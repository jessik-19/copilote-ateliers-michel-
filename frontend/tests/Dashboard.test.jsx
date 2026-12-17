import { StrictMode } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import Chat from '../src/pages/Chat.jsx'
import Dashboard from '../src/pages/Dashboard.jsx'
import { SERVER_ERROR, countCalls, mockApi, normalizeSpaces } from './helpers.js'

const KPIS = {
  devis_en_cours: 30,
  montant_en_cours_ht: 210450,
  taux_transformation_pct: 44.8,
  ca_signe_ht: 157238,
  nb_devis: 95,
  periode: '2026',
  origine: 'sql',
}
const MONTHLY = [
  { mois: '2026-10', signe_ht: 12000, en_attente_ht: 8000 },
  { mois: '2026-11', signe_ht: 9000, en_attente_ht: 15000 },
]
const CLIENTS = ['M. Hamon', 'Mme Pasquier']
// Routes lues par les filtres du tableau de bord.
const FILTER_ROUTES = { '/kpis/monthly': { body: MONTHLY }, '/clients': { body: CLIENTS } }
const NO_ALERTS = { date_reference: '2026-12-16', alertes: [] }
const ANSWER = {
  trouve: true,
  reponse: 'K-Line a un accord actif.',
  sources: [{ code: 'Accords_Fournisseurs', libelle: 'Accords fournisseurs', reference: null }],
}

// StrictMode monte chaque composant deux fois, comme en développement.
function renderApp() {
  render(
    <StrictMode>
      <MemoryRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/question" element={<Chat />} />
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  )
}

describe('tableau de bord', () => {
  it("affiche les quatre indicateurs de l'API", async () => {
    mockApi({ ...FILTER_ROUTES, '/kpis': { body: KPIS }, '/alerts': { body: NO_ALERTS } })
    renderApp()
    const getValue = (label) =>
      normalizeSpaces(screen.getByRole('heading', { name: label }).nextSibling.textContent)
    expect(await screen.findByText('30 devis attendent une réponse.')).toBeInTheDocument()
    expect(getValue('Devis en cours')).toBe('30')
    expect(getValue('Montant en cours HT')).toBe('210 450 €')
    expect(getValue('Taux de transformation')).toBe('44,8 %')
    expect(getValue('CA signé HT')).toBe('157 238 €')
    expect(await screen.findByText('Aucune alerte aujourd’hui')).toBeInTheDocument()
  })

  it('garde les indicateurs visibles si les alertes échouent', async () => {
    mockApi({ ...FILTER_ROUTES, '/kpis': { body: KPIS }, '/alerts': SERVER_ERROR })
    renderApp()
    expect(await screen.findByRole('alert')).toHaveTextContent('Les devis sont indisponibles.')
    expect(await screen.findByText('30 devis attendent une réponse.')).toBeInTheDocument()
  })

  it("envoie la question rapide une seule fois et affiche la réponse avec sa source", async () => {
    const fetchMock = mockApi({
      ...FILTER_ROUTES,
      '/kpis': { body: KPIS },
      '/alerts': { body: NO_ALERTS },
      '/ask': { body: ANSWER },
    })
    renderApp()
    const submit = screen.getByRole('button', { name: 'Demander' })
    expect(submit).toBeDisabled()
    await userEvent.type(screen.getByLabelText('TVA, règles RGE ou fournisseurs'), 'Quel accord ?')
    await userEvent.click(submit)
    expect(await screen.findByText(ANSWER.reponse)).toBeInTheDocument()
    expect(screen.getByText('Quel accord ?')).toBeInTheDocument()
    expect(screen.getByText('Accords_Fournisseurs')).toBeInTheDocument()
    expect(countCalls(fetchMock, '/ask')).toBe(1)
  })

  it('recharge les indicateurs avec la période et le client choisis', async () => {
    const fetchMock = mockApi({
      ...FILTER_ROUTES,
      '/kpis': [{ body: KPIS }, { body: { ...KPIS, periode: '2026-T4', nb_devis: 8 } }],
      '/alerts': { body: NO_ALERTS },
    })
    renderApp()
    const yearSelect = screen.getByLabelText('Année')
    const quarterSelect = screen.getByLabelText('Trimestre')
    const monthSelect = screen.getByLabelText('Mois')
    const clientSelect = screen.getByLabelText('Client')
    expect(quarterSelect).toBeDisabled()
    await screen.findByRole('option', { name: '2026' })
    await screen.findByRole('option', { name: 'Mme Pasquier' })

    await userEvent.selectOptions(yearSelect, '2026')
    expect(screen.getByRole('option', { name: 'T4 (oct. – déc.)' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'novembre' })).toBeInTheDocument()
    await userEvent.selectOptions(monthSelect, '2026-11')
    // Un trimestre et un mois s'excluent : choisir le trimestre vide le mois.
    await userEvent.selectOptions(quarterSelect, '4')
    expect(monthSelect).toHaveValue('')
    await userEvent.selectOptions(clientSelect, 'Mme Pasquier')
    expect(await screen.findByText(/8 devis au total/)).toBeInTheDocument()
    const lastUrl = fetchMock.mock.calls
      .map(([url]) => new URL(url))
      .filter((url) => url.pathname === '/kpis')
      .at(-1)
    expect(lastUrl.searchParams.get('periode')).toBe('2026-T4')
    expect(lastUrl.searchParams.get('client')).toBe('Mme Pasquier')

    await userEvent.click(screen.getByRole('button', { name: 'Effacer les filtres' }))
    expect(yearSelect).toHaveValue('')
    expect(quarterSelect).toHaveValue('')
    expect(clientSelect).toHaveValue('')
  })

  it('affiche une erreur claire si la période est refusée', async () => {
    mockApi({
      ...FILTER_ROUTES,
      '/kpis': [
        { body: KPIS },
        { status: 422, body: { error: { code: 'INVALID_INPUT', message: 'Période invalide.' } } },
      ],
      '/alerts': { body: NO_ALERTS },
    })
    renderApp()
    await screen.findByRole('option', { name: '2026' })
    await userEvent.selectOptions(screen.getByLabelText('Année'), '2026')
    expect(await screen.findByText('Période invalide.')).toBeInTheDocument()
  })
})
