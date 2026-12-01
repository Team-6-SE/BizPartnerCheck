import { describe, expect, it, vi } from 'vitest'

import { request } from '@/api/client'
import { deleteMember, inviteMember } from './users'

vi.mock('@/api/client', () => ({ request: vi.fn() }))

describe('user management API', () => {
  it('sends deletion to the member endpoint using DELETE', async () => {
    vi.mocked(request).mockResolvedValueOnce({ message: 'User removed.' })

    await deleteMember('72f46cb2-37d1-45f1-b93f-5cd09f8882aa')

    expect(request).toHaveBeenCalledWith(
      '/users/72f46cb2-37d1-45f1-b93f-5cd09f8882aa',
      { method: 'DELETE' },
    )
  })

  it('posts invitations to the backend with the selected role', async () => {
    vi.mocked(request).mockResolvedValueOnce({})

    await inviteMember('new@example.test', 'New User', 'checker')

    expect(request).toHaveBeenCalledWith('/users/invitations', {
      method: 'POST',
      body: JSON.stringify({
        email: 'new@example.test',
        name: 'New User',
        role: 'checker',
      }),
    })
  })
})
