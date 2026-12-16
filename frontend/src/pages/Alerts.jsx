import { useState } from 'react'
import AlertItem from '../components/AlertItem.jsx'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import { useApi } from '../hooks/useApi.js'
import { isQuoteAlert, sortAlerts } from '../utils/alerts.js'
import { formatDate } from '../utils/format.js'
import './Alerts.css'

const FILTERS = [
  { id: 'all', label: 'Toutes', matches: () => true },
  { id: 'agreements', label: 'Accords fournisseurs', matches: (alert) => !isQuoteAlert(alert) },
  { id: 'quotes', label: 'Devis sans réponse', matches: isQuoteAlert },
]

// Nombre d'alertes affichées avant le clic sur « Afficher les … alertes ».
const SHORT_LIST_LENGTH = 10

function AlertBoard({ data }) {
  const [filterId, setFilterId] = useState('all')
  const [isExpanded, setIsExpanded] = useState(false)

  const alerts = sortAlerts(data.alertes)
  const filteredAlerts = alerts.filter(FILTERS.find((filter) => filter.id === filterId).matches)
  const visibleAlerts = isExpanded ? filteredAlerts : filteredAlerts.slice(0, SHORT_LIST_LENGTH)

  function selectFilter(id) {
    setFilterId(id)
    setIsExpanded(false)
  }

  return (
    <>
      <p>Situation au {formatDate(data.date_reference)}</p>
      <div className="alert-filters">
        {FILTERS.map((filter) => (
          <button
            key={filter.id}
            type="button"
            aria-pressed={filter.id === filterId}
            onClick={() => selectFilter(filter.id)}
          >
            {filter.label} ({alerts.filter(filter.matches).length})
          </button>
        ))}
      </div>
      <div className="panel">
        {filteredAlerts.length === 0 ? (
          <p className="alert-empty">
            {alerts.length === 0 ? 'Aucune alerte aujourd’hui.' : 'Aucune alerte de ce type.'}
          </p>
        ) : (
          <ul className="alert-list">
            {visibleAlerts.map((alert) => (
              <AlertItem key={`${alert.type}-${alert.objet}`} alert={alert} />
            ))}
          </ul>
        )}
        {filteredAlerts.length > SHORT_LIST_LENGTH && (
          <button
            type="button"
            className="button button-secondary"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            {isExpanded ? 'Réduire la liste' : `Afficher les ${filteredAlerts.length} alertes`}
          </button>
        )}
      </div>
    </>
  )
}

function Alerts() {
  const { status, data, error, reload } = useApi('/alerts')
  return (
    <section>
      <h1>Alertes</h1>
      {status === 'loading' && <Loading text="Recherche des alertes…" />}
      {status === 'error' && <ErrorMessage error={error} onRetry={reload} />}
      {status === 'success' && <AlertBoard data={data} />}
    </section>
  )
}

export default Alerts
