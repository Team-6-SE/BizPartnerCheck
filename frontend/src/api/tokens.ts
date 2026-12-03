import { request } from '@/api/client'

/** What software with the token may do: "checker" runs checks, "reviewer" only reads. */
export type TokenScope = 'checker' | 'reviewer'
export type TokenStatus = 'active' | 'expired' | 'revoked'

export type ApiToken = {
  id: string
  name: string
  scope: TokenScope
  client_id: string
  created_by: string | null
  created_at: string
  expires_at: string
  last_used_at: string | null
  revoked_at: string | null
  status: TokenStatus
}

/** Only the answer to creating a token holds the secret; it is never shown again. */
export type CreatedApiToken = ApiToken & {
  client_secret: string
  token_url: string
}

export const listApiTokens = () => request<ApiToken[]>('/api-tokens')

export const createApiToken = (name: string, scope: TokenScope, expiresInDays: number) =>
  request<CreatedApiToken>('/api-tokens', {
    method: 'POST',
    body: JSON.stringify({ name, scope, expires_in_days: expiresInDays }),
  })

export const revokeApiToken = (id: string) =>
  request<ApiToken>(`/api-tokens/${encodeURIComponent(id)}/revoke`, { method: 'POST' })
