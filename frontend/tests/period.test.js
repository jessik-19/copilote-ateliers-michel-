import { describe, expect, it } from 'vitest'
import {
  buildPeriod,
  buildPeriodChoices,
  isMonthInPeriod,
  parsePeriod,
  withQuery,
} from '../src/utils/period.js'

describe('périodes du tableau de bord', () => {
  it("propose les années, puis les trimestres et les mois de l'année choisie", () => {
    const choices = buildPeriodChoices(['2025-12', '2026-01', '2026-02', '2026-11'], '2026')
    expect(choices.years).toEqual(['2025', '2026'])
    expect(choices.quarters).toEqual([
      { value: '1', label: 'T1 (janv. – mars)' },
      { value: '4', label: 'T4 (oct. – déc.)' },
    ])
    expect(choices.months.map((month) => month.label)).toEqual(['janvier', 'février', 'novembre'])
  })

  it("ne propose ni trimestre ni mois tant qu'aucune année n'est choisie", () => {
    const choices = buildPeriodChoices(['2026-01'], '')
    expect(choices.quarters).toEqual([])
    expect(choices.months).toEqual([])
  })

  it('passe des trois listes à la période de GET /kpis, et inversement', () => {
    expect(buildPeriod({ year: '', quarter: '', month: '' })).toBe('')
    expect(buildPeriod({ year: '2026', quarter: '', month: '' })).toBe('2026')
    expect(buildPeriod({ year: '2026', quarter: '4', month: '' })).toBe('2026-T4')
    expect(buildPeriod({ year: '2026', quarter: '', month: '2026-11' })).toBe('2026-11')
    expect(parsePeriod('2026-T4')).toEqual({ year: '2026', quarter: '4', month: '' })
    expect(parsePeriod('2026-11')).toEqual({ year: '2026', quarter: '', month: '2026-11' })
    expect(parsePeriod('')).toEqual({ year: '', quarter: '', month: '' })
  })

  it('reconnaît les mois compris dans une année, un trimestre ou un mois', () => {
    expect(isMonthInPeriod('2026-11', '')).toBe(true)
    expect(isMonthInPeriod('2026-11', '2026')).toBe(true)
    expect(isMonthInPeriod('2026-11', '2026-T4')).toBe(true)
    expect(isMonthInPeriod('2026-09', '2026-T4')).toBe(false)
    expect(isMonthInPeriod('2026-11', '2026-11')).toBe(true)
    expect(isMonthInPeriod('2026-10', '2026-11')).toBe(false)
  })

  it("n'ajoute à l'adresse que les paramètres remplis", () => {
    expect(withQuery('/kpis', { periode: '', client: '' })).toBe('/kpis')
    expect(withQuery('/kpis', { periode: '2026-T4', client: 'M. Hamon' })).toBe(
      '/kpis?periode=2026-T4&client=M.+Hamon',
    )
  })
})
