import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AlertItem from '../components/AlertItem.jsx'
import DashboardFilters from '../components/DashboardFilters.jsx'
import KpiWindow from '../components/KpiWindow.jsx'
import MonthlyRevenueChart from '../components/MonthlyRevenueChart.jsx'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import SampleDataNotice from '../components/SampleDataNotice.jsx'
import { useApi } from '../hooks/useApi.js'
import { isQuoteAlert, sortAlerts } from '../utils/alerts.js'
import { withQuery } from '../utils/period.js'
import { QUESTION_MAX_LENGTH, QUESTION_MIN_LENGTH } from '../utils/question.js'
import './Dashboard.css'

const euroFormat = new Intl.NumberFormat('fr-FR', {
  style: 'currency',
  currency: 'EUR',
  maximumFractionDigits: 0,
})
const numberFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 })

function getPendingText(count) {
  if (count === 0) return 'Aucun devis en attente.'
  if (count === 1) return '1 devis attend une réponse.'
  return `${numberFormat.format(count)} devis attendent une réponse.`
}

// Les noms des champs de `kpis` sont ceux renvoyés par GET /kpis.
function KpiSection({ kpis, isUpdating }) {
  return (
    <div className={isUpdating ? 'is-updating' : undefined} aria-busy={isUpdating}>
      <p className="dashboard-summary">{getPendingText(kpis.devis_en_cours)}</p>
      <SampleDataNotice source={kpis.origine} />
      <KpiWindow
        sashes={[
          [
            { label: 'Devis en cours', value: numberFormat.format(kpis.devis_en_cours) },
            { label: 'Montant en cours HT', value: euroFormat.format(kpis.montant_en_cours_ht) },
          ],
          [
            {
              label: 'Taux de transformation',
              value: `${numberFormat.format(kpis.taux_transformation_pct)} %`,
            },
            { label: 'CA signé HT', value: euroFormat.format(kpis.ca_signe_ht) },
          ],
        ]}
      />
      <p className="dashboard-period">
        Période : {kpis.periode} · {numberFormat.format(kpis.nb_devis)} devis au total
      </p>
    </div>
  )
}

// Aperçu : les deux premiers accords et les deux premiers devis à relancer.
function AlertsPreview() {
  const { status, data, error, reload } = useApi('/alerts')
  if (status === 'loading') return <Loading text="Recherche des alertes…" />
  if (status === 'error') return <ErrorMessage error={error} onRetry={reload} />

  const alerts = sortAlerts(data.alertes)
  const preview = [
    ...alerts.filter((alert) => !isQuoteAlert(alert)).slice(0, 2),
    ...alerts.filter(isQuoteAlert).slice(0, 2),
  ]
  return (
    <section className="panel">
      <h2>
        {alerts.length === 0
          ? 'Aucune alerte aujourd’hui'
          : `${alerts.length} alerte${alerts.length > 1 ? 's' : ''}`}
      </h2>
      <ul className="alert-list">
        {preview.map((alert) => (
          <AlertItem key={`${alert.type}-${alert.objet}`} alert={alert} />
        ))}
      </ul>
      {alerts.length > 0 && (
        <Link className="dashboard-link" to="/alertes">
          Voir toutes les alertes
        </Link>
      )}
    </section>
  )
}

// La question est envoyée par l'écran Référentiel, qui affiche la réponse et ses sources.
function QuickQuestion() {
  const [question, setQuestion] = useState('')
  const navigate = useNavigate()

  function handleSubmit(event) {
    event.preventDefault()
    navigate('/question', { state: { question: question.trim() } })
  }

  return (
    <section className="panel">
      <h2>Question au référentiel</h2>
      <form className="quick-question" onSubmit={handleSubmit}>
        <label htmlFor="quick-question">TVA, règles RGE ou fournisseurs</label>
        <input
          id="quick-question"
          className="text-input"
          value={question}
          maxLength={QUESTION_MAX_LENGTH}
          autoComplete="off"
          placeholder="Quel fournisseur a un accord actif ?"
          onChange={(event) => setQuestion(event.target.value)}
        />
        <button
          type="submit"
          className="button"
          disabled={question.trim().length < QUESTION_MIN_LENGTH}
        >
          Demander
        </button>
      </form>
    </section>
  )
}

function Dashboard() {
  const [filters, setFilters] = useState({ period: '', client: '' })
  const kpisPath = withQuery('/kpis', { periode: filters.period, client: filters.client })
  const { status, data, error, isUpdating, reload } = useApi(kpisPath)
  return (
    <>
      <h1>Bonjour Bruno</h1>
      <DashboardFilters period={filters.period} client={filters.client} onChange={setFilters} />
      {status === 'loading' && <Loading text="Chargement des indicateurs…" />}
      {status === 'error' && <ErrorMessage error={error} onRetry={reload} />}
      {status === 'success' && <KpiSection kpis={data} isUpdating={isUpdating} />}
      <MonthlyRevenueChart period={filters.period} client={filters.client} />
      <div className="dashboard-panels">
        <AlertsPreview />
        <QuickQuestion />
      </div>
    </>
  )
}

export default Dashboard
