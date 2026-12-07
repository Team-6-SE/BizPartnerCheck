import type { RequiredLicence } from '@/api/check-runs'
import i18n from '@/i18n'

/** One sentence about the required licences of a run (S4.7). */
export function requiredSummary(items: RequiredLicence[]): string {
  const missing = items.filter((item) => item.state === 'missing').length
  const unknown = items.filter((item) => item.state === 'unknown').length
  const total = items.length
  if (total === 1) {
    if (missing) return i18n.t('requiredLicences.single.missing')
    if (unknown) return i18n.t('requiredLicences.single.unknown')
    return i18n.t('requiredLicences.single.held')
  }
  if (missing) return i18n.t('requiredLicences.missing', { count: missing, total })
  if (unknown) return i18n.t('requiredLicences.unknown', { count: unknown, total })
  return i18n.t('requiredLicences.allHeld', { total })
}
