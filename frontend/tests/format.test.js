import { describe, expect, it } from 'vitest'
import { formatDate, formatDecimal, formatPrice } from '../src/utils/format.js'
import { normalizeSpaces } from './helpers.js'

describe('formats français', () => {
  it('affiche un prix avec deux décimales', () => {
    expect(normalizeSpaces(formatPrice(1877.25))).toBe('1 877,25 €')
    expect(normalizeSpaces(formatPrice(609))).toBe('609,00 €')
  })

  it('affiche un nombre sans décimale inutile', () => {
    expect(formatDecimal(5.5)).toBe('5,5')
    expect(formatDecimal(25)).toBe('25')
  })

  it('affiche une date sans décalage de jour', () => {
    expect(formatDate('2026-12-31')).toBe('31 décembre 2026')
    expect(formatDate('2026-01-06')).toBe('6 janvier 2026')
  })
})
