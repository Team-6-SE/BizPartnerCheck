import { afterEach, describe, expect, it, vi } from 'vitest'

import { createApiToken, revokeApiToken } from './tokens'

const request = vi.hoisted(() => vi.fn())
vi.mock('@/api/client', () => ({ request }))

afterEach(() => request.mockReset())

describe('API token requests', () => {
  it('create sends name, scope and lifetime in days', async () => {
    await createApiToken('SAP', 'reviewer', 30)

    expect(request).toHaveBeenCalledWith('/api-tokens', {
      method: 'POST',
      body: JSON.stringify({ name: 'SAP', scope: 'reviewer', expires_in_days: 30 }),
    })
  })

  it('revoke posts to the token and encodes its ID', async () => {
    await revokeApiToken('a/b')

    expect(request).toHaveBeenCalledWith('/api-tokens/a%2Fb/revoke', { method: 'POST' })
  })
})
