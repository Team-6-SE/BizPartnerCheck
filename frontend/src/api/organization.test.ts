import { describe, expect, it, vi } from 'vitest'

import { nameConfirmed } from './organization'

// The API client loads the sign-in module, which needs a browser window.
vi.mock('@/auth/oidc', () => ({}))

describe('nameConfirmed', () => {
  it('needs the exact organisation name', () => {
    expect(nameConfirmed('Muster Bau GmbH', 'Muster Bau GmbH')).toBe(true)
    expect(nameConfirmed('  Muster Bau GmbH ', 'Muster Bau GmbH')).toBe(true)
    expect(nameConfirmed('muster bau gmbh', 'Muster Bau GmbH')).toBe(false)
    expect(nameConfirmed('Muster Bau', 'Muster Bau GmbH')).toBe(false)
    expect(nameConfirmed('', 'Muster Bau GmbH')).toBe(false)
  })
})
