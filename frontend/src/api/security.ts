import { request, requestFile } from './client'

/** Event types of the security log (backend: app/security/events.py). */
/** Event types; their names are in the translations (securityLog.events). */
export const SECURITY_EVENT_TYPES = [
  'SIGN_IN',
  'SIGN_IN_FAILED',
  'SIGN_OUT',
  'ACCOUNT_LOCKED',
  'PASSWORD_CHANGED',
  'PASSWORD_RESET_REQUESTED',
  'MFA_ENABLED',
  'MFA_REMOVED',
  'USER_CREATED',
  'USER_UPDATED',
  'USER_DELETED',
  'ROLE_ASSIGNED',
  'ROLE_REMOVED',
  'API_TOKEN_CREATED',
  'API_TOKEN_REVOKED',
  'DATA_EXPORTED',
  'CHECK_DECISION',
] as const

export type SecurityEventType = (typeof SECURITY_EVENT_TYPES)[number]

export type SecurityEvent = {
  id: string
  occurred_at: string
  event_type: SecurityEventType | string
  /** One sentence for people, e.g. "Signed in with password and one-time code". */
  summary: string
  /** Who did it. */
  actor_email: string | null
  /** Whom it concerns, e.g. the user whose role was changed. */
  subject_email: string | null
  ip_address: string | null
  source: 'keycloak' | 'app' | string
}

export type SecurityEventPage = {
  items: SecurityEvent[]
  /** Pass as `before` to load older entries; null on the last page. */
  next_cursor: string | null
  /** ok: false when the newest Keycloak events could not be fetched. */
  sync: { ok: boolean; message: string | null; imported: number }
}

export type SecurityEventFilters = {
  eventType?: SecurityEventType
  /** Inclusive start, e.g. local midnight of the first day. */
  from?: Date
  /** Exclusive end, e.g. local midnight after the last day. */
  to?: Date
}

function query(filters: SecurityEventFilters, extra: Record<string, string> = {}): string {
  const params = new URLSearchParams(extra)
  if (filters.eventType) params.set('event_type', filters.eventType)
  if (filters.from) params.set('from', filters.from.toISOString())
  if (filters.to) params.set('to', filters.to.toISOString())
  const text = params.toString()
  return text ? `?${text}` : ''
}

export function listSecurityEvents(
  filters: SecurityEventFilters,
  before?: string | null,
  signal?: AbortSignal,
): Promise<SecurityEventPage> {
  const extra: Record<string, string> = { limit: '50' }
  if (before) extra.before = before
  return request<SecurityEventPage>(`/security-events${query(filters, extra)}`, { signal })
}

/** The filtered log as CSV file. The export itself is written to the log. */
export function exportSecurityEvents(filters: SecurityEventFilters): Promise<{ blob: Blob; filename: string }> {
  return requestFile(`/security-events/export${query(filters)}`, 60_000)
}
