import { formatDate } from '../utils/format.js'
import './AlertItem.css'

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

function getLabel(alert) {
  if (alert.type === 'devis_sans_reponse' && alert.niveau === 'attention') return 'À relancer'
  return LEVEL_LABELS[alert.niveau] ?? alert.niveau
}

function AlertItem({ alert }) {
  return (
    <li className="alert-item">
      <div>
        <p className="alert-message">{alert.message}</p>
        <p className="alert-detail">
          {alert.echeance &&
            `${DATE_LABELS[alert.type] ?? 'Échéance'} : ${formatDate(alert.echeance)} · `}
          Source : {alert.source.libelle}
        </p>
      </div>
      <span className={`alert-tag alert-tag-${alert.niveau}`}>{getLabel(alert)}</span>
    </li>
  )
}

export default AlertItem
