import { useApi } from '../hooks/useApi.js'
import { formatMonth, formatShortMonth, isMonthInPeriod, withQuery } from '../utils/period.js'
import { ErrorMessage, Loading } from './RequestStates.jsx'
import './MonthlyRevenueChart.css'

const euroFormat = new Intl.NumberFormat('fr-FR', {
  style: 'currency',
  currency: 'EUR',
  maximumFractionDigits: 0,
})
const thousandFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 })

// « 23 000 € » devient « 23 k€ » au-dessus des barres, pour rester lisible sur mobile.
function formatThousands(amount) {
  return `${thousandFormat.format(amount / 1000)} k€`
}

// Texte affiché au survol d'une barre.
function getMonthSummary(item) {
  const signed = euroFormat.format(item.signe_ht)
  const pending = euroFormat.format(item.en_attente_ht)
  return `${formatMonth(item.mois)} : ${signed} signés, ${pending} en attente`
}

// Montants signés et en attente par mois (GET /kpis/monthly), filtrés par client.
// Les mois hors de la période choisie restent visibles mais estompés.
function MonthlyRevenueChart({ period, client }) {
  const { status, data, error, isUpdating, reload } = useApi(
    withQuery('/kpis/monthly', { client }),
  )

  let content
  if (status === 'loading') content = <Loading text="Chargement des montants par mois…" />
  else if (status === 'error') content = <ErrorMessage error={error} onRetry={reload} />
  else if (data.length === 0) content = <p>Aucun devis pour ce client.</p>
  else {
    const maxTotal = Math.max(...data.map((item) => item.signe_ht + item.en_attente_ht), 1)
    content = (
      <div className={isUpdating ? 'is-updating' : undefined} aria-busy={isUpdating}>
        <ul className="revenue-legend">
          <li>
            <span className="revenue-swatch revenue-signed" aria-hidden="true" /> Signé HT
          </li>
          <li>
            <span className="revenue-swatch revenue-pending" aria-hidden="true" /> En attente HT
          </li>
        </ul>
        <ol className="revenue-bars" aria-hidden="true">
          {data.map((item) => {
            const total = item.signe_ht + item.en_attente_ht
            const isOutside = !isMonthInPeriod(item.mois, period)
            return (
              <li
                key={item.mois}
                className={isOutside ? 'revenue-month is-outside' : 'revenue-month'}
                title={getMonthSummary(item)}
              >
                <span className="revenue-total">{total > 0 ? formatThousands(total) : ''}</span>
                <span className="revenue-stack" style={{ height: `${(total / maxTotal) * 100}%` }}>
                  {item.en_attente_ht > 0 && (
                    <span className="revenue-pending" style={{ flexGrow: item.en_attente_ht }} />
                  )}
                  {item.signe_ht > 0 && (
                    <span className="revenue-signed" style={{ flexGrow: item.signe_ht }} />
                  )}
                </span>
                <span className="revenue-label">{formatShortMonth(item.mois)}</span>
              </li>
            )
          })}
        </ol>
        {/* Même données en tableau, pour les lecteurs d'écran. */}
        <table className="visually-hidden">
          <caption>Montants des devis par mois</caption>
          <thead>
            <tr>
              <th scope="col">Mois</th>
              <th scope="col">Signé HT</th>
              <th scope="col">En attente HT</th>
            </tr>
          </thead>
          <tbody>
            {data.map((item) => (
              <tr key={item.mois}>
                <th scope="row">{formatMonth(item.mois)}</th>
                <td>{euroFormat.format(item.signe_ht)}</td>
                <td>{euroFormat.format(item.en_attente_ht)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )
  }

  return (
    <section className="panel revenue-chart">
      <h2>Chiffre d’affaires par mois</h2>
      {content}
    </section>
  )
}

export default MonthlyRevenueChart
