import { describe, expect, it } from 'vitest'
import { buildPeriodOptions, isMonthInPeriod, withQuery } from '../src/utils/period.js'

describe('périodes du tableau de bord', () => {
  it("propose l'année, ses quatre trimestres puis ses mois", () => {
    const options = buildPeriodOptions(['2026-01', '2026-02'])
    expect(options.map((option) => option.value)).toEqual([
      '2026', '2026-T1', '2026-T2', '2026-T3', '2026-T4', '2026-01', '2026-02',
    ])
    expect(options[6].label).toBe('février 2026')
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
