import { describe, expect, it } from 'vitest'

import { firstDayOfMonth } from './days'

describe('firstDayOfMonth', () => {
  it('uses the local month, also on its first and last day', () => {
    expect(firstDayOfMonth(new Date(2027, 0, 1, 0, 30))).toBe('2027-01-01')
    expect(firstDayOfMonth(new Date(2026, 11, 31, 23, 30))).toBe('2026-12-01')
  })
})
