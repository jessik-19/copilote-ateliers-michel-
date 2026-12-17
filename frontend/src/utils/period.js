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

// Périodes proposées par le filtre, au format attendu par GET /kpis :
// l'année, ses trimestres, puis ses mois, pour chaque année présente dans `months`.
export function buildPeriodOptions(months) {
  const years = [...new Set(months.map((month) => month.slice(0, 4)))]
  return years.flatMap((year) => [
    { value: year, label: `Année ${year}` },
    ...[1, 2, 3, 4].map((quarter) => ({
      value: `${year}-T${quarter}`,
      label: `Trimestre ${quarter} ${year}`,
    })),
    ...months
      .filter((month) => month.startsWith(year))
      .map((month) => ({ value: month, label: formatMonth(month) })),
  ])
}

// Indique si le mois '2026-11' fait partie de la période '2026', '2026-T4' ou '2026-11'.
export function isMonthInPeriod(month, period) {
  if (!period) return true
  if (period.length === 4) return month.startsWith(period)
  if (period.includes('-T')) {
    const quarter = Number(period.slice(-1))
    const monthNumber = Number(month.slice(5, 7))
    return month.startsWith(period.slice(0, 4)) && Math.ceil(monthNumber / 3) === quarter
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
