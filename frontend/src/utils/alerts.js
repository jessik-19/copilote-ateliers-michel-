export function isQuoteAlert(alert) {
  return alert.type === 'devis_sans_reponse'
}

// Alertes critiques d'abord, puis accords fournisseurs, puis devis à relancer.
// À rang égal, l'ordre de l'API est conservé.
export function sortAlerts(alerts) {
  const getRank = (alert) => {
    if (alert.niveau === 'critique') return 0
    return isQuoteAlert(alert) ? 2 : 1
  }
  return [...alerts].sort((first, second) => getRank(first) - getRank(second))
}
