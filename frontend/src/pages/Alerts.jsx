import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import { useApi } from '../hooks/useApi.js'
import { formatDate } from '../utils/format.js'
import './Alerts.css'

// Libellés des niveaux renvoyés par GET /alerts.
const LEVEL_LABELS = {
  critique: 'Critique',
  attention: 'À surveiller',
  info: 'Information',
}

// Le champ `echeance` n'a pas le même sens selon le type d'alerte.
const DATE_LABELS = {
  accord_expire: 'Fin de l’accord',
  accord_expire_bientot: 'Fin de l’accord',
  devis_sans_reponse: 'Devis envoyé le',
}

function AlertItem({ alert }) {
  return (
    <li className={`alert-item alert-${alert.niveau}`}>
      <span className="alert-level">{LEVEL_LABELS[alert.niveau] ?? alert.niveau}</span>
      <p className="alert-message">{alert.message}</p>
      <p className="alert-detail">
        {alert.echeance &&
          `${DATE_LABELS[alert.type] ?? 'Échéance'} : ${formatDate(alert.echeance)} · `}
        Source : {alert.source.libelle}
      </p>
    </li>
  )
}

// L'API renvoie les alertes déjà triées, de la plus urgente à la moins urgente.
function AlertList({ data }) {
  return (
    <>
      <p className="alert-date">Situation au {formatDate(data.date_reference)}</p>
      {data.alertes.length === 0 ? (
        <p className="request-state">Aucune alerte aujourd’hui.</p>
      ) : (
        <ul className="alert-list">
          {data.alertes.map((alert) => (
            <AlertItem key={`${alert.type}-${alert.objet}`} alert={alert} />
          ))}
        </ul>
      )}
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
      {status === 'success' && <AlertList data={data} />}
    </section>
  )
}

export default Alerts
