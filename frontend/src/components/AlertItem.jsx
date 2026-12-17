import { formatDate, formatPrice } from '../utils/format.js'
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

// `nb_relances` vaut null pour les accords : rien n'est affiché dans ce cas.
function getReminderText(count) {
  if (count == null) return null
  if (count === 0) return 'jamais relancé'
  return `${count} relance${count > 1 ? 's' : ''}`
}

// Montant HT, date et relances, séparés par des points, puis la source.
function getDetailParts(alert) {
  return [
    alert.montant_ht != null && `${formatPrice(alert.montant_ht)} HT`,
    alert.echeance && `${DATE_LABELS[alert.type] ?? 'Échéance'} : ${formatDate(alert.echeance)}`,
    getReminderText(alert.nb_relances),
    `Source : ${alert.source.libelle}`,
  ].filter(Boolean)
}

function AlertItem({ alert }) {
  return (
    <li className="alert-item">
      <div>
        <p className="alert-message">{alert.message}</p>
        <p className="alert-detail">{getDetailParts(alert).join(' · ')}</p>
      </div>
      <span className={`alert-tag alert-tag-${alert.niveau}`}>{getLabel(alert)}</span>
    </li>
  )
}

export default AlertItem
