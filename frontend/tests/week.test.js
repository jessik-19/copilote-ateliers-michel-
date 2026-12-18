import { describe, expect, it } from 'vitest'
import { formatWeek, getIsoWeek, getMonday, getWeekCount } from '../src/utils/week.js'

describe('semaines du brief', () => {
  it('donne le numéro de semaine ISO d’une date', () => {
    expect(getIsoWeek(new Date(2026, 11, 17))).toEqual({ year: 2026, week: 51 })
    expect(getIsoWeek(new Date(2026, 0, 1))).toEqual({ year: 2026, week: 1 })
    // Le 1er janvier 2027 est un vendredi : il appartient à la dernière semaine de 2026.
    expect(getIsoWeek(new Date(2027, 0, 1))).toEqual({ year: 2026, week: 53 })
  })

  it('compte 52 ou 53 semaines selon l’année', () => {
    expect(getWeekCount(2026)).toBe(53)
    expect(getWeekCount(2025)).toBe(52)
  })

  it('affiche la semaine en dates, du lundi au vendredi', () => {
    expect(getMonday(2026, 49)).toEqual(new Date(2026, 10, 30))
    expect(formatWeek(2026, 49)).toBe('du lundi 30 nov. au vendredi 4 déc. 2026')
    expect(formatWeek(2026, 1)).toBe('du lundi 29 déc. 2025 au vendredi 2 janv. 2026')
  })
})
