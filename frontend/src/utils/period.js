const monthName = new Intl.DateTimeFormat('fr-FR', { month: 'long' })
const shortMonthName = new Intl.DateTimeFormat('fr-FR', { month: 'short' })

function toDate(month) {
  const [year, monthNumber] = month.split('-').map(Number)
  return new Date(year, monthNumber - 1, 1)
}

// '2026-11' -> « novembre 2026 »
export function formatMonth(month) {
  return `${monthName.format(toDate(month))} ${month.slice(0, 4)}`
}

// '2026-11' -> « nov. »
export function formatShortMonth(month) {
  return shortMonthName.format(toDate(month))
}

const QUARTER_MONTHS = ['janv. – mars', 'avr. – juin', 'juil. – sept.', 'oct. – déc.']

// Numéro du trimestre d'un mois '2026-11' -> 4.
function getQuarter(month) {
  return Math.ceil(Number(month.slice(5, 7)) / 3)
}

// Découpe une période de GET /kpis ('2026', '2026-T4' ou '2026-11') en année, trimestre et mois.
export function parsePeriod(period) {
  const year = period.slice(0, 4)
  if (period.includes('-T')) return { year, quarter: period.slice(-1), month: '' }
  if (period.length === 7) return { year, quarter: '', month: period }
  return { year, quarter: '', month: '' }
}

// Inverse de parsePeriod : le mois l'emporte sur le trimestre, qui l'emporte sur l'année.
export function buildPeriod({ year, quarter, month }) {
  if (!year) return ''
  if (month) return month
  if (quarter) return `${year}-T${quarter}`
  return year
}

// Choix des trois listes du filtre, tirés des mois renvoyés par GET /kpis/monthly.
// Les trimestres et les mois proposés sont ceux de l'année choisie qui ont des devis.
export function buildPeriodChoices(months, year) {
  const yearMonths = year ? months.filter((month) => month.startsWith(year)) : []
  const quarters = [...new Set(yearMonths.map(getQuarter))]
  return {
    years: [...new Set(months.map((month) => month.slice(0, 4)))],
    quarters: quarters.map((quarter) => ({
      value: String(quarter),
      label: `T${quarter} (${QUARTER_MONTHS[quarter - 1]})`,
    })),
    months: yearMonths.map((month) => ({ value: month, label: monthName.format(toDate(month)) })),
  }
}

// Indique si le mois '2026-11' fait partie de la période '2026', '2026-T4' ou '2026-11'.
export function isMonthInPeriod(month, period) {
  if (!period) return true
  if (period.length === 4) return month.startsWith(period)
  if (period.includes('-T')) {
    const quarter = Number(period.slice(-1))
    return month.startsWith(period.slice(0, 4)) && getQuarter(month) === quarter
  }
  return month === period
}

// Construit l'adresse d'une route en ignorant les paramètres vides.
export function withQuery(path, params) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== '' && value != null),
  ).toString()
  return query ? `${path}?${query}` : path
}
