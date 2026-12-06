import { describe, expect, it, vi } from 'vitest'

import { authorText } from './notes'

// The API client loads the sign-in module, which needs a browser window.
vi.mock('@/auth/oidc', () => ({}))

describe('authorText', () => {
  const author = { type: 'user', id: 'u-1', name: 'Anna Muster', email: 'anna@example.com' }

  it('shows name and e-mail', () => {
    expect(authorText(author)).toBe('Anna Muster (anna@example.com)')
  })

  it('shows what is known', () => {
    expect(authorText({ ...author, email: null })).toBe('Anna Muster')
    expect(authorText({ ...author, name: null })).toBe('anna@example.com')
    expect(authorText({ ...author, name: null, email: null })).toBe('User u-1')
    expect(authorText({ type: 'api_token', id: 't-1', name: null, email: null })).toBe('API token')
  })
})
