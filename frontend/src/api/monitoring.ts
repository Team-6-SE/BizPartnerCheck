import { request } from '@/api/client'

export type SourceHealth = {
  source: string
  status: 'healthy' | 'degraded' | 'stale' | 'unknown'
  last_success: string | null
  last_error: string | null
  last_checked: string | null
  data_age_hours: number | null
  consecutive_failures: number
  alert: boolean
}

export type MonitoringResponse = {
  checked_at: string
  sources: SourceHealth[]
}

export const getSourceHealth = () =>
  request<MonitoringResponse>('/admin/monitoring/sources')
