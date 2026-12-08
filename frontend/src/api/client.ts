import { getAccessToken, renewAccessToken, signIn, signedInMomentsAgo } from '@/auth/oidc'
import i18n, { currentLanguage } from '@/i18n'

/** An error the user can read. `code` comes from the backend, e.g. "duplicate_partner". */
export class ApiError extends Error {
  readonly status: number
  readonly code?: string
  readonly field?: string

  constructor(message: string, status: number, code?: string, field?: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.field = field
  }
}

const TIMEOUT_MS = 15_000

// Read when the error happens, so they are in the language of that moment (S9.2).
const SERVER_UNAVAILABLE = () => i18n.t('apiErrors.unreachable')
const SESSION_ENDED = () => i18n.t('apiErrors.sessionEnded')
const NO_ORGANIZATION = () => i18n.t('apiErrors.noOrganization')
// Shown instead of sending the user to Keycloak again and again (see docs/authentication.md).
const SIGN_IN_NOT_ACCEPTED = () => i18n.t('apiErrors.signInNotAccepted')

/** Calls the backend with the user's token and returns the JSON answer. */
export async function request<T>(path: string, init?: RequestInit, timeoutMs = TIMEOUT_MS): Promise<T> {
  const response = await authorizedFetch(path, init, timeoutMs)
  return (await response.json()) as T
}

/** Downloads a file from the backend (e.g. a CSV export) with the user's token. */
export async function requestFile(path: string, timeoutMs = TIMEOUT_MS): Promise<{ blob: Blob; filename: string }> {
  const response = await authorizedFetch(path, undefined, timeoutMs)
  const disposition = response.headers.get('Content-Disposition') ?? ''
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? 'download'
  return { blob: await response.blob(), filename }
}

/** fetch with token, one renewal on 401 and errors as ApiError; returns only successful answers. */
async function authorizedFetch(path: string, init: RequestInit | undefined, timeoutMs: number): Promise<Response> {
  const token = await getAccessToken()
  let response = await send(path, init, timeoutMs, token)

  if (response.status === 401 && token) {
    // The token may have expired a moment ago: renew it once and try again.
    const renewed = await renewAccessToken()
    if (renewed) {
      response = await send(path, init, timeoutMs, renewed)
      if (response.status === 401) {
        // A brand-new token is refused: signing in again would not help.
        const error = await toApiError(response)
        throw new ApiError(SIGN_IN_NOT_ACCEPTED(), 401, error.code)
      }
    }
  }
  if (response.status === 401) {
    const error = await toApiError(response)
    if (signedInMomentsAgo()) throw new ApiError(SIGN_IN_NOT_ACCEPTED(), 401, error.code)
    signIn().catch(() => {
      // Keycloak not reachable: the message below is all the user can get.
    })
    throw new ApiError(SESSION_ENDED(), 401, error.code)
  }

  if (!response.ok) {
    const error = await toApiError(response)
    if (response.status === 403 && error.code === 'no_organization') {
      throw new ApiError(NO_ORGANIZATION(), 403, error.code)
    }
    throw error
  }
  return response
}

async function send(
  path: string,
  init: RequestInit | undefined,
  timeoutMs: number,
  token: string | null,
): Promise<Response> {
  try {
    return await fetch(`/api/v1${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        // The backend answers in this language (messages, explanations, reports).
        'Accept-Language': currentLanguage(),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
      // Never spin forever (also when the caller can cancel the request).
      signal: init?.signal
        ? AbortSignal.any([init.signal, AbortSignal.timeout(timeoutMs)])
        : AbortSignal.timeout(timeoutMs),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw new ApiError(i18n.t('apiErrors.timeout'), 0)
    }
    throw new ApiError(SERVER_UNAVAILABLE(), 0)
  }
}

async function toApiError(response: Response): Promise<ApiError> {
  let body: unknown = null
  try {
    body = await response.json()
  } catch {
    // No JSON body, e.g. the dev proxy could not reach the backend.
  }

  const detail = (body as { detail?: unknown } | null)?.detail
  if (detail && typeof detail === 'object' && 'message' in detail) {
    const { message, code, field } = detail as { message: string; code?: string; field?: string }
    return new ApiError(message, response.status, code, field)
  }
  if (response.status >= 500) {
    return new ApiError(SERVER_UNAVAILABLE(), response.status)
  }
  return new ApiError(i18n.t('apiErrors.failed', { status: response.status }), response.status)
}

