import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { PRODUCTS } from '../src/data/products.js'

describe('liste des produits', () => {
  it('reprend exactement les références du référentiel nettoyé', () => {
    const csv = readFileSync('../data/clean/produits.csv', 'utf8').trim().split(/\r?\n/)
    const expectedRefs = csv.slice(1).map((row) => row.split(',')[0])
    expect(PRODUCTS.map((product) => product.ref).sort()).toEqual(expectedRefs.sort())
  })

  it('ne contient aucun prix', () => {
    for (const product of PRODUCTS) {
      expect(Object.keys(product).sort()).toEqual([
        'category',
        'material',
        'name',
        'ref',
        'shape',
      ])
    }
  })
})
