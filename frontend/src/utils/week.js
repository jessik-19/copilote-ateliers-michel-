// Semaines au sens ISO (du lundi au dimanche, la semaine 1 contient le premier jeudi de l'année),
// la numérotation utilisée par GET /morning-brief?semaine=S49.

const DAY_IN_MS = 24 * 60 * 60 * 1000
const dayFormat = new Intl.DateTimeFormat('fr-FR', {
  weekday: 'long',
  day: 'numeric',
  month: 'short',
})

// Numéro de semaine et année ISO d'une date : le 17/12/2026 donne { year: 2026, week: 51 }.
export function getIsoWeek(date) {
  const day = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()))
  // On se place sur le jeudi de la semaine : son année est l'année de la semaine.
  const weekDay = day.getUTCDay() || 7
  day.setUTCDate(day.getUTCDate() + 4 - weekDay)
  const year = day.getUTCFullYear()
  const week = Math.ceil(((day - Date.UTC(year, 0, 1)) / DAY_IN_MS + 1) / 7)
  return { year, week }
}

// Nombre de semaines de l'année (52 ou 53) : le 28 décembre est toujours dans la dernière.
export function getWeekCount(year) {
  return getIsoWeek(new Date(year, 11, 28)).week
}

// Lundi de la semaine `week` de l'année `year`.
export function getMonday(year, week) {
  const january4 = new Date(year, 0, 4)
  const monday = new Date(january4)
  monday.setDate(january4.getDate() - ((january4.getDay() || 7) - 1) + (week - 1) * 7)
  return monday
}

// (2026, 49) -> « du lundi 30 nov. au vendredi 4 déc. 2026 »
// (2026, 1) -> « du lundi 29 déc. 2025 au vendredi 2 janv. 2026 »
export function formatWeek(year, week) {
  const monday = getMonday(year, week)
  const friday = new Date(monday)
  friday.setDate(monday.getDate() + 4)
  // L'année du lundi n'est écrite que si la semaine est à cheval sur deux années.
  const mondayYear = monday.getFullYear() === friday.getFullYear() ? '' : ` ${monday.getFullYear()}`
  return `du ${dayFormat.format(monday)}${mondayYear} au ${dayFormat.format(friday)} ${friday.getFullYear()}`
}
