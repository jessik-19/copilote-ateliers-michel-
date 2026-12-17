import { useApi } from '../hooks/useApi.js'
import { buildPeriod, buildPeriodChoices, parsePeriod } from '../utils/period.js'

// Filtres du tableau de bord. La période se choisit en trois listes : année, trimestre, mois.
// Les années, trimestres et mois viennent de GET /kpis/monthly, les clients de GET /clients.
// Si une liste ne se charge pas, son filtre est désactivé.
function DashboardFilters({ period, client, onChange }) {
  const months = useApi('/kpis/monthly')
  const clients = useApi('/clients')

  const selected = parsePeriod(period)
  const choices = buildPeriodChoices(
    months.status === 'success' ? months.data.map((item) => item.mois) : [],
    selected.year,
  )
  const clientNames = clients.status === 'success' ? clients.data : []
  const hasFilter = period !== '' || client !== ''

  // Changer d'année repart de l'année entière ; un trimestre et un mois s'excluent.
  function changePeriod(changes) {
    onChange({ period: buildPeriod({ ...selected, ...changes }), client })
  }

  return (
    <div className="dashboard-filters">
      <label>
        Année
        <select
          className="text-input"
          value={selected.year}
          disabled={choices.years.length === 0}
          onChange={(event) => changePeriod({ year: event.target.value, quarter: '', month: '' })}
        >
          <option value="">Toutes les années</option>
          {choices.years.map((year) => (
            <option key={year} value={year}>
              {year}
            </option>
          ))}
        </select>
      </label>
      <label>
        Trimestre
        <select
          className="text-input"
          value={selected.quarter}
          disabled={!selected.year}
          onChange={(event) => changePeriod({ quarter: event.target.value, month: '' })}
        >
          <option value="">Toute l’année</option>
          {choices.quarters.map((quarter) => (
            <option key={quarter.value} value={quarter.value}>
              {quarter.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Mois
        <select
          className="text-input"
          value={selected.month}
          disabled={!selected.year}
          onChange={(event) => changePeriod({ month: event.target.value, quarter: '' })}
        >
          <option value="">Tous les mois</option>
          {choices.months.map((month) => (
            <option key={month.value} value={month.value}>
              {month.label}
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
