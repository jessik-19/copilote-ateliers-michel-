import { useApi } from '../hooks/useApi.js'
import { buildPeriodOptions } from '../utils/period.js'

// Filtres du tableau de bord. Les périodes viennent des mois de GET /kpis/monthly,
// et les clients de GET /clients. Si une liste ne se charge pas, son filtre est désactivé.
function DashboardFilters({ period, client, onChange }) {
  const months = useApi('/kpis/monthly')
  const clients = useApi('/clients')

  const periodOptions =
    months.status === 'success' ? buildPeriodOptions(months.data.map((item) => item.mois)) : []
  const clientNames = clients.status === 'success' ? clients.data : []
  const hasFilter = period !== '' || client !== ''

  return (
    <div className="dashboard-filters">
      <label>
        Période
        <select
          className="text-input"
          value={period}
          disabled={periodOptions.length === 0}
          onChange={(event) => onChange({ period: event.target.value, client })}
        >
          <option value="">Toutes les périodes</option>
          {periodOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Client
        <select
          className="text-input"
          value={client}
          disabled={clientNames.length === 0}
          onChange={(event) => onChange({ period, client: event.target.value })}
        >
          <option value="">Tous les clients</option>
          {clientNames.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <button
        type="button"
        className="button button-secondary"
        disabled={!hasFilter}
        onClick={() => onChange({ period: '', client: '' })}
      >
        Effacer les filtres
      </button>
    </div>
  )
}

export default DashboardFilters
