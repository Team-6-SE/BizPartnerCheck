import { describe, expect, it } from 'vitest'

import { formattersFor } from '@/i18n/format'
import { amount, percent, statementDate } from './financial-indicator'

describe('financial indicator figures', () => {
  it('keeps the statement date on its day', () => {
    const day = statementDate('2025-12-31')
    expect([day.getFullYear(), day.getMonth(), day.getDate()]).toEqual([2025, 11, 31])
  })

  it('formats amounts and ratios in the language', () => {
    const en = formattersFor('en')
    const de = formattersFor('de')
    expect(amount(-85000, 'EUR', en)).toBe('-€85,000')
    expect(amount(1250000, 'EUR', de).replace(/\s/g, ' ')).toBe('€ 1.250.000')
    expect(percent(26, en)).toBe('26.0%')
    expect(percent(-13.3, de).replace(/\s/g, ' ')).toBe('-13,3 %')
  })

})
