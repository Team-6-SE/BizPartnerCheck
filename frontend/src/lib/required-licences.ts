import type { RequiredLicence } from '@/api/check-runs'

/** One sentence about the required licences of a run (S4.7). */
export function requiredSummary(items: RequiredLicence[]): string {
  const missing = items.filter((item) => item.state === 'missing').length
  const unknown = items.filter((item) => item.state === 'unknown').length
  if (missing) return `${missing} of ${items.length} required ${items.length === 1 ? 'licence' : 'licences'} ${missing === 1 ? 'is' : 'are'} missing.`
  if (unknown) return `${unknown} of ${items.length} required ${items.length === 1 ? 'licence' : 'licences'} could not be checked.`
  return items.length === 1 ? 'The partner holds the required licence.' : `The partner holds all ${items.length} required licences.`
}
