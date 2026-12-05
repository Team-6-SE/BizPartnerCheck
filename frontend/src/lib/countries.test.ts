import { describe, expect, it } from 'vitest'

import { isForeign, vatCountry } from './countries'

describe('vatCountry', () => {
  it('names the country of the VAT prefix', () => {
    expect(vatCountry('DE123456789')).toBe('Germany (DE)')
    expect(vatCountry('ATU12345678')).toBe('Austria (AT)')
    expect(vatCountry('EL123456789')).toBe('Greece (EL)')
  })

  it('is null without a VAT number', () => {
    expect(vatCountry(null)).toBeNull()
    expect(vatCountry('')).toBeNull()
  })
})

describe('isForeign', () => {
  it('is true for every country except Austria', () => {
    expect(isForeign('DE123456789')).toBe(true)
    expect(isForeign('ATU12345678')).toBe(false)
    // Added by the Austrian company register number only.
    expect(isForeign(null)).toBe(false)
  })
})
