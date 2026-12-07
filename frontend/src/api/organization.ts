import { request, requestFile } from './client'

/** The signed-in user's organisation (backend: app/organization/router.py). */
export type Organization = {
  id: string
  name: string
  /** Own VAT number, sent to VIES as the requester; null until an admin sets it. */
  vat_number: string | null
  /** Checks older than this are deleted automatically (S6.5). */
  retention_years: number
}

export type ExportLanguage = 'en' | 'de'

/** Org admins only: every check as ZIP (checks.json, checks.csv and a PDF per check). */
export function exportAllChecks(language: ExportLanguage): Promise<{ blob: Blob; filename: string }> {
  // Many PDFs take a while: wait up to two minutes.
  return requestFile(`/organization/export?lang=${language}`, 120_000)
}

export type DeletedOrganization = {
  message: string
  deleted: Record<string, number>
  users_removed: number
  users_not_removed: number
}

/** Org admins only: deletes the organisation with all data and accounts. Cannot be undone. */
export function deleteOrganization(confirmName: string): Promise<DeletedOrganization> {
  return request<DeletedOrganization>('/organization/delete', {
    method: 'POST',
    body: JSON.stringify({ confirm_name: confirmName }),
  })
}

/** The delete button only works once the exact name is typed (the backend checks it too). */
export function nameConfirmed(typed: string, name: string): boolean {
  return typed.trim() === name
}

export function getOrganization(signal?: AbortSignal): Promise<Organization> {
  return request<Organization>('/organization', { signal })
}

/** Org admins only. An empty value removes the number. */
export function updateOrganizationVatNumber(vatNumber: string): Promise<Organization> {
  return request<Organization>('/organization', {
    method: 'PUT',
    body: JSON.stringify({ vat_number: vatNumber.trim() || null }),
  })
}
