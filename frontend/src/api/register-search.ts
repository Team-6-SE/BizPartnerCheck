import { request } from './client'

/** A company in the Firmenbuch found by its name (S3.3, backend docs/register-search.md). */
export type RegisterMatch = {
  register_number: string
  name: string
  seat: string | null
  legal_form: string | null
  court: string | null
  /** active, or deleted / historical (shown, but marked so nobody picks it by mistake). */
  status: 'active' | 'deleted' | 'historical'
}

export type RegisterSearchResult = {
  name: string
  matches: RegisterMatch[]
  /** More than one current company matches: the user has to choose. */
  unclear: boolean
  /** The register had more matches than are shown. */
  truncated: boolean
  /** Fake answers (FIRMENBUCH_ADAPTER=fake-...), not from the register. */
  fake: boolean
}

export const MIN_SEARCH_LENGTH = 3

export function searchRegister(name: string): Promise<RegisterSearchResult> {
  return request<RegisterSearchResult>(`/register-search?${new URLSearchParams({ name })}`)
}
