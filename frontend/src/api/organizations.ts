import { request } from '@/api/client'

export type PlatformOrganization = {
  id: string
  name: string
  created_at: string
  status: 'active' | 'suspended'
  user_count: number
  check_count: number
}

export const listPlatformOrganizations = () =>
  request<PlatformOrganization[]>('/admin/organizations')

export const changePlatformOrganizationStatus = (id: string, suspended: boolean) =>
  request<PlatformOrganization>(`/admin/organizations/${encodeURIComponent(id)}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ suspended }),
  })

export const deletePlatformOrganization = (id: string, confirmName: string) =>
  request<{ message: string }>(`/admin/organizations/${encodeURIComponent(id)}/delete`, {
    method: 'POST',
    body: JSON.stringify({ confirm_name: confirmName }),
  })
