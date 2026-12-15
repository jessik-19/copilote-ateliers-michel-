const priceFormat = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })
const decimalFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 })
const longDateFormat = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' })

// 1877.25 -> « 1 877,25 € »
export function formatPrice(amount) {
  return priceFormat.format(amount)
}

// 5.5 -> « 5,5 »
export function formatDecimal(value) {
  return decimalFormat.format(value)
}

// '2026-12-31' -> « 31 décembre 2026 »
// L'heure est précisée pour lire la date en heure locale et non en UTC.
export function formatDate(isoDate) {
  return longDateFormat.format(new Date(`${isoDate}T00:00:00`))
}
