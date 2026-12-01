import { request } from './client'
import type { CheckRunStatus, OverallLevel } from './check-runs'

/** One check run in the history (backend app/checks/history.py, docs/check-history.md). */
export type HistoryItem = {
  id: string
  partner_id: string
  company_name: string | null
  vat_number: string | null
  company_register_number: string | null
  partner_archived: boolean
  status: CheckRunStatus
  sources: string[]
  started_at: string
  finished_at: string | null
  /** Keycloak user ID, and the name at the time of the run (null for older runs). */
  started_by: string | null
  started_by_name: string | null
  /** null while the run is running. */
  overall_level: OverallLevel | null
  overall_summary: string | null
}

export type HistoryPage = {
  items: HistoryItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

/** Someone who started runs in the organisation (for the user filter). */
export type HistoryUser = { id: string; name: string | null }

/** The filters of the history page; empty values are left out. */
export type HistoryFilters = {
  partnerId?: string
  partner?: string
  identifier?: string
  /** Days in the user's time zone, "YYYY-MM-DD"; both included. */
  from?: string
  to?: string
  overall?: OverallLevel[]
  startedBy?: string
  page?: number
  pageSize?: number
}

/** Local midnight at the start of `day` ("YYYY-MM-DD"), as an ISO time with offset (UTC). */
export function startOfDay(day: string): string | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day)
  if (!match) return null
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
  return Number.isNaN(date.getTime()) ? null : date.toISOString()
}

/** Local midnight after `day`: the end of the range is the whole day. */
export function endOfDay(day: string): string | null {
  const start = startOfDay(day)
  if (!start) return null
  const date = new Date(start)
  date.setDate(date.getDate() + 1)
  return date.toISOString()
}

/** The query string for GET /history. */
export function historyQuery(filters: HistoryFilters): string {
  const params = new URLSearchParams()
  const text = (name: string, value: string | undefined) => {
    const trimmed = value?.trim()
    if (trimmed) params.set(name, trimmed)
  }
  text('partner_id', filters.partnerId)
  text('partner', filters.partner)
  text('identifier', filters.identifier)
  const from = filters.from ? startOfDay(filters.from) : null
  if (from) params.set('date_from', from)
  const to = filters.to ? endOfDay(filters.to) : null
  if (to) params.set('date_to', to)
  for (const level of filters.overall ?? []) params.append('overall', level)
  text('started_by', filters.startedBy)
  if (filters.page && filters.page > 1) params.set('page', String(filters.page))
  if (filters.pageSize) params.set('page_size', String(filters.pageSize))
  const query = params.toString()
  return query ? `?${query}` : ''
}

export function listHistory(filters: HistoryFilters, signal?: AbortSignal): Promise<HistoryPage> {
  return request<HistoryPage>(`/history${historyQuery(filters)}`, { signal })
}

export function listHistoryUsers(): Promise<HistoryUser[]> {
  return request<HistoryUser[]>('/history/users')
}
