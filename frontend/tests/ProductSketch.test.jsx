import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import ProductSketch from '../src/components/ProductSketch.jsx'
import { PRODUCTS } from '../src/data/products.js'

function drawSketch(productRef) {
  return render(<ProductSketch productRef={productRef} />).container.innerHTML
}

describe('croquis des produits', () => {
  it.each(PRODUCTS.map((product) => [product.ref]))('dessine %s', (ref) => {
    expect(drawSketch(ref)).not.toBe(drawSketch(''))
  })

  it('affiche un cadre vide pour une référence inconnue', () => {
    expect(drawSketch('XX-01')).toBe(drawSketch(''))
  })
})
