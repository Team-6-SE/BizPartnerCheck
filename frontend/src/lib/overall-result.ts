import type { CheckRun, OverallLevel } from '@/api/check-runs'
import type { CheckResult, Partner } from '@/api/partners'
import i18n from '@/i18n'

/** Words for the overall traffic light (S5.2). Never colour alone: every level has a name and an icon. */

export function levelTitle(level: OverallLevel): string {
  return i18n.t(`overall.levelTitle.${level}`)
}

/** Short word for badges, e.g. in the partner list. */
export function levelShort(level: OverallLevel): string {
  return i18n.t(`overall.levelShort.${level}`)
}

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

/** "45 minutes", "3 hours", "2 days": how long `from` was before `to`. */
export function duration(from: string, to: string): string {
  const ms = Math.max(0, new Date(to).getTime() - new Date(from).getTime())
  if (ms < HOUR) return i18n.t('overall.minutes', { count: Math.max(1, Math.round(ms / MINUTE)) })
  if (ms < DAY) return i18n.t('overall.hours', { count: Math.round(ms / HOUR) })
  return i18n.t('overall.days', { count: Math.round(ms / DAY) })
}

/**
 * How old the source's data was when it was retrieved (acceptance criterion: data age).
 * Imported lists (BMF) have a list date; live sources answer with current data.
 */
export function dataAge(check: CheckResult): string {
  if (check.status === 'NOT_APPLICABLE') return i18n.t('overall.age.notAsked')
  if (check.status === 'ERROR') return i18n.t('overall.age.noData')
  if (!check.data_as_of) return i18n.t('overall.age.live')
  return i18n.t('overall.age.listAge', { duration: duration(check.data_as_of, check.checked_at) })
}

/**
 * A negative result and missing information must look different (acceptance criterion):
 * FINDING is "problem", ERROR is "missing", REVIEW asks a person, the rest is fine.
 */
export type ResultKind = 'problem' | 'missing' | 'review' | 'not-applicable' | 'fine'

export function resultKind(status: CheckResult['status'] | null): ResultKind {
  if (status === 'FINDING') return 'problem'
  if (status === 'ERROR' || status === null) return 'missing'
  if (status === 'REVIEW') return 'review'
  if (status === 'NOT_APPLICABLE') return 'not-applicable'
  return 'fine'
}

export function kindText(kind: ResultKind): string {
  return i18n.t(`overall.kind.${kind}`)
}

/**
 * The overall result to show for a partner in the list: the run just finished on this
 * page, else the latest finished run the backend knows (so it is still there after a reload).
 */
export function latestOverallOf(
  partner: Pick<Partner, 'latest_overall'>,
  finished: CheckRun | undefined,
): { level: OverallLevel; summary: string; runId: string } | null {
  if (finished?.overall) return { level: finished.overall.level, summary: finished.overall.summary, runId: finished.id }
  const latest = partner.latest_overall
  if (latest) return { level: latest.level, summary: latest.summary, runId: latest.run_id }
  return null
}

/**
 * The information-only notice (T5.2.4, T9.4.3). The backend sends the same text with every
 * finished result (app/checks/overall.py, DISCLAIMER) in the language of the request; this copy is
 * shown while a run is still running.
 */
export function disclaimer(): string {
  return i18n.t('overall.disclaimer')
}
