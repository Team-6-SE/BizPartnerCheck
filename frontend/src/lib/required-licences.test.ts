import { describe, expect, it } from 'vitest'

import type { RequiredLicence } from '@/api/check-runs'
import { requiredSummary } from './required-licences'

function item(state: RequiredLicence['state']): RequiredLicence {
  return { trade: state, name: 'Baumeister', label: 'Master builder', state, explanation: '', licences: [] }
}

describe('requiredSummary', () => {
  it('names missing licences first', () => {
    expect(requiredSummary([item('held'), item('missing'), item('unknown')])).toBe(
      '1 of 3 required licences is missing.',
    )
  })

  it('counts several missing licences', () => {
    expect(requiredSummary([item('missing'), item('missing')])).toBe('2 of 2 required licences are missing.')
  })

  it('says when licences could not be checked', () => {
    expect(requiredSummary([item('held'), item('unknown')])).toBe('1 of 2 required licences could not be checked.')
  })

  it('says when every licence is held', () => {
    expect(requiredSummary([item('held')])).toBe('The partner holds the required licence.')
    expect(requiredSummary([item('held'), item('held')])).toBe('The partner holds all 2 required licences.')
  })
})
