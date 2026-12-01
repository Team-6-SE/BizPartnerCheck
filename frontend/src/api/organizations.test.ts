import { describe, expect, it, vi } from 'vitest'

import { request } from '@/api/client'
import {
  changePlatformOrganizationStatus,
  deletePlatformOrganization,
  listPlatformOrganizations,
} from './organizations'

vi.mock('@/api/client', () => ({ request: vi.fn() }))

describe('platform organization API', () => {
  it('lists organizations', async () => {
    vi.mocked(request).mockResolvedValueOnce([])

    await listPlatformOrganizations()

    expect(request).toHaveBeenCalledWith('/admin/organizations')
  })

  it('updates organization suspension status', async () => {
    vi.mocked(request).mockResolvedValueOnce({})

    await changePlatformOrganizationStatus('org/1', true)

    expect(request).toHaveBeenCalledWith('/admin/organizations/org%2F1/status', {
      method: 'PATCH',
      body: JSON.stringify({ suspended: true }),
    })
  })

  it('sends the typed confirmation for deletion', async () => {
    vi.mocked(request).mockResolvedValueOnce({ message: 'Organization deleted.' })

    await deletePlatformOrganization('org-1', 'Example Ltd')

    expect(request).toHaveBeenCalledWith('/admin/organizations/org-1/delete', {
      method: 'POST',
      body: JSON.stringify({ confirm_name: 'Example Ltd' }),
    })
  })
})
