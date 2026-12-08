import type { RunChange } from '@/api/check-runs'
import type { CheckResult, CheckStatus, Licence } from '@/api/partners'
import i18n from '@/i18n'

/** Words and small rules for check results, shared by the partner list and the partner page. */

export type Labels = Record<CheckStatus, string>

type SourceKey = 'VIES' | 'BMF' | 'HFU' | 'FIRMENBUCH' | 'GISA'

const SOURCE_KEYS: Record<SourceKey, 'vies' | 'bmf' | 'hfu' | 'firmenbuch' | 'gisa'> = {
  VIES: 'vies',
  BMF: 'bmf',
  HFU: 'hfu',
  FIRMENBUCH: 'firmenbuch',
  GISA: 'gisa',
}

/**
 * The words for one source's statuses, in the current language. VIES: OK means the VAT number is
 * valid. BMF list: FINDING means listed. HFU list: OK means listed (no withholding needed).
 * Firmenbuch: OK means registered and active. GISA: OK means at least one active licence.
 */
function labelsOf(key: SourceKey): Labels {
  const name = SOURCE_KEYS[key]
  return {
    OK: i18n.t(`results.labels.${name}.OK`),
    FINDING: i18n.t(`results.labels.${name}.FINDING`),
    REVIEW: i18n.t(`results.labels.${name}.REVIEW`),
    NOT_APPLICABLE: i18n.t('results.notApplicable'),
    ERROR: i18n.t('results.error'),
  }
}


/** The backend names sources in capitals ("VIES", "BMF", "HFU", "FIRMENBUCH"); compare without case. */
function isSource(source: string, name: SourceKey): boolean {
  return source.toUpperCase() === name
}

/** The words for a result depend on the source: "Invalid" (VIES) is not "Listed" (BMF). */
export function labelsFor(source: string): Labels {
  if (isSource(source, 'BMF')) return labelsOf('BMF')
  if (isSource(source, 'HFU')) return labelsOf('HFU')
  if (isSource(source, 'FIRMENBUCH')) return labelsOf('FIRMENBUCH')
  if (isSource(source, 'GISA')) return labelsOf('GISA')
  return labelsOf('VIES')
}

/** How a source is named for people. */
export function sourceName(source: string): string {
  if (isSource(source, 'BMF')) return i18n.t('results.sources.bmf')
  if (isSource(source, 'HFU')) return i18n.t('results.sources.hfu')
  if (isSource(source, 'FIRMENBUCH')) return 'Firmenbuch'
  return source.toUpperCase()
}

const MAX_LIST_AGE_MS = 24 * 60 * 60 * 1000

/** Imported lists (BMF): older than 24 hours when the check ran. */
export function isStale(check: CheckResult): boolean {
  if (!check.data_as_of) return false
  return new Date(check.checked_at).getTime() - new Date(check.data_as_of).getTime() > MAX_LIST_AGE_MS
}

/**
 * The word on the badge. A Firmenbuch FINDING is either a flag (deleted, insolvency, ...)
 * or "no company with this number"; the two must look different.
 */
export function statusLabel(check: CheckResult, labels: Labels = labelsFor(check.source)): string {
  if (check.status === 'FINDING' && check.register_details?.found === false) return i18n.t('results.notInRegister')
  // GISA: "no licence found" (many companies need none, REVIEW) is not the same as
  // "only ended licences" (FINDING). Older results gave FINDING for it.
  if ((check.status === 'REVIEW' || check.status === 'FINDING') && check.licences?.length === 0) {
    return i18n.t('results.noLicenceFound')
  }
  return labels[check.status]
}

/** VIES said "valid" but the country shares neither name nor address (VIES answers "---"). */
export function viesWithoutDetails(check: CheckResult): boolean {
  return isSource(check.source, 'VIES') && check.status === 'OK' && !check.company_name && !check.address
}

/** Words for a change between two runs, e.g. "Valid → Invalid" (the words depend on the source). */
export function changeText(change: RunChange): string {
  const labels = labelsFor(change.source)
  return `${labels[change.previous_status]} → ${labels[change.status]}`
}

/** "insolvency proceedings" -> "Insolvency proceedings". */
export function sentenceCase(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** The register writes roles in capitals ("GESELLSCHAFTER/IN"); show them in sentence case. */
export function roleText(role: string | null): string {
  if (!role) return i18n.t('results.function')
  // Only words in capitals change: "GESCHÄFTSFÜHRER/IN (handelsrechtlich)" -> "Geschäftsführer/in (handelsrechtlich)".
  const lowered = role.replace(/\S+/g, (word) => (word.length > 1 && word === word.toUpperCase() ? word.toLowerCase() : word))
  return lowered === role ? role : sentenceCase(lowered)
}

/** "2 licences, 1 active" for the partner list. */
export function licenceSummary(licences: Licence[]): string {
  const active = licences.filter((licence) => licence.state === 'active').length
  return i18n.t('results.licenceSummary', { count: licences.length, active })
}

export function licenceStateLabel(state: Licence['state']): string {
  return i18n.t(`results.licenceState.${state}`)
}
