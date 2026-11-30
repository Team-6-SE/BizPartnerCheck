import { describe, expect, it, vi } from 'vitest'

import { endOfDay, historyQuery, startOfDay } from './history'

// The API client loads the sign-in module, which needs a browser window.
vi.mock('@/auth/oidc', () => ({}))

describe('startOfDay and endOfDay', () => {
  it('are local midnight before and after the day', () => {
    const start = new Date(startOfDay('2026-11-20')!)
    const end = new Date(endOfDay('2026-11-20')!)

    expect([start.getFullYear(), start.getMonth(), start.getDate(), start.getHours()]).toEqual([2026, 10, 20, 0])
    expect([end.getFullYear(), end.getMonth(), end.getDate(), end.getHours()]).toEqual([2026, 10, 21, 0])
  })

  it('handle the end of a month', () => {
    const end = new Date(endOfDay('2026-12-31')!)
    expect([end.getFullYear(), end.getMonth(), end.getDate()]).toEqual([2027, 0, 1])
  })

  it('give null for anything that is not a day', () => {
    expect(startOfDay('')).toBeNull()
    expect(startOfDay('20.11.2026')).toBeNull()
    expect(endOfDay('soon')).toBeNull()
  })
})

describe('historyQuery', () => {
  it('is empty without filters', () => {
    expect(historyQuery({})).toBe('')
    expect(historyQuery({ partner: '  ', overall: [], page: 1 })).toBe('')
  })

  it('sends every filter the backend knows', () => {
    const params = new URLSearchParams(
      historyQuery({
        partnerId: 'p-1',
        partner: ' Muster ',
        identifier: 'ATU 1234',
        from: '2026-11-01',
        to: '2026-11-30',
        overall: ['RED', 'YELLOW'],
        startedBy: 'user-1',
        page: 3,
        pageSize: 50,
      }).slice(1),
    )

    expect(params.get('partner_id')).toBe('p-1')
    expect(params.get('partner')).toBe('Muster')
    expect(params.get('identifier')).toBe('ATU 1234')
    expect(params.get('date_from')).toBe(startOfDay('2026-11-01'))
    expect(params.get('date_to')).toBe(endOfDay('2026-11-30'))
    expect(params.getAll('overall')).toEqual(['RED', 'YELLOW'])
    expect(params.get('started_by')).toBe('user-1')
    expect(params.get('page')).toBe('3')
    expect(params.get('page_size')).toBe('50')
  })

  it('leaves out a day that cannot be read', () => {
    expect(historyQuery({ from: 'tomorrow' })).toBe('')
  })
})
