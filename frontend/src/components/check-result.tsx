import { CircleCheckIcon, CircleXIcon, TriangleAlertIcon } from 'lucide-react'

import type { CheckResult, CheckStatus, Licence, RegisterDetails } from '@/api/partners'
import { Badge } from '@/components/ui/badge'
import {
  isStale,
  labelsFor,
  licenceStateLabel,
  licenceSummary,
  roleText,
  sentenceCase,
  statusLabel,
  viesWithoutDetails,
  type Labels,
} from '@/lib/check-results'
import { useTranslation } from 'react-i18next'
import { useFormat, type Formatters } from '@/i18n/format'

/** One check result, shown the same way in the partner list and on the partner page. */


export function CheckResultView({
  check,
  labels = labelsFor(check.source),
  fresh = false,
  showDetails = false,
}: {
  check: CheckResult
  labels?: Labels
  fresh?: boolean
  /** Also show the registered name and address (the partner list shows them next to the partner). */
  showDetails?: boolean
}) {
  const { t } = useTranslation()
  const format = useFormat()
  const stale = isStale(check)
  // Firmenbuch results bring their own block (legal form, seat, flags, persons).
  const register = check.register_details
  return (
    <div
      data-fresh={fresh ? true : undefined}
      className="flex flex-col items-start gap-1 data-fresh:animate-in data-fresh:fade-in-0 data-fresh:duration-200 data-fresh:ease-out-strong motion-reduce:animate-none"
    >
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <StatusBadge status={check.status} labels={labels} label={statusLabel(check, labels)} />
        <time dateTime={check.checked_at} className="text-xs text-muted-foreground tabular-nums">
          {format.dateTime(check.checked_at)}
        </time>
      </div>
      {!register && showDetails && check.status === 'OK' && check.company_name && (
        <p className="text-sm">{check.company_name}</p>
      )}
      {!register && showDetails && check.status === 'OK' && check.address && (
        <p className="text-sm whitespace-pre-line text-muted-foreground">{check.address}</p>
      )}
      {register && showDetails && register.found && (
        <RegisterDetailsView details={register} name={check.company_name} address={check.address} />
      )}
      {check.licences && check.licences.length > 0 && !showDetails && (
        <p className="text-xs text-muted-foreground">{licenceSummary(check.licences)}</p>
      )}
      {check.licences && check.licences.length > 0 && showDetails && <LicenceList licences={check.licences} />}
      {viesWithoutDetails(check) && (
        <p className="text-xs text-muted-foreground">{t('checkResult.viesNoDetails')}</p>
      )}
      {check.consultation_number && (
        <p className="text-xs text-muted-foreground">
          {t('checkResult.consultationNumber')} <span className="font-mono">{check.consultation_number}</span>
        </p>
      )}
      {(check.status !== 'OK' || stale) && check.message && (
        <p className="text-xs text-muted-foreground">{check.message}</p>
      )}
      {check.data_as_of && (
        <p
          className={
            stale
              ? 'flex items-center gap-1 text-xs text-amber-700 dark:text-amber-400'
              : 'text-xs text-muted-foreground'
          }
        >
          {stale && <TriangleAlertIcon aria-hidden className="size-3" />}
          {t('checkResult.listAsOf')}{' '}
          <time dateTime={check.data_as_of}>{format.date(check.data_as_of)}</time>
          {stale && ` ${t('checkResult.olderThan24h')}`}
        </p>
      )}
    </div>
  )
}

export function StatusBadge({
  status,
  labels,
  label = labels[status],
}: {
  status: CheckStatus
  labels: Labels
  /** Another word than the source's usual one, e.g. "Not in register". */
  label?: string
}) {
  if (status === 'OK') {
    return (
      <Badge variant="outline">
        <CircleCheckIcon data-icon="inline-start" className="text-emerald-600 dark:text-emerald-400" />
        {label}
      </Badge>
    )
  }
  if (status === 'FINDING') {
    return (
      <Badge variant="destructive">
        <CircleXIcon data-icon="inline-start" />
        {label}
      </Badge>
    )
  }
  if (status === 'NOT_APPLICABLE') {
    // Not a warning: the source simply does not cover this partner.
    return <Badge variant="outline">{label}</Badge>
  }
  return (
    <Badge variant="outline">
      <TriangleAlertIcon data-icon="inline-start" className="text-amber-600 dark:text-amber-400" />
      {label}
    </Badge>
  )
}

/** "2020-01-15" as a date for people; anything else as it is. */
function registerDay(value: string, format: Formatters): string {
  const parsed = new Date(`${value.slice(0, 10)}T12:00:00`)
  return Number.isNaN(parsed.getTime()) ? value : format.date(parsed)
}

/** What the Firmenbuch says about the company: the data the check needs and nothing more. */
function RegisterDetailsView({
  details,
  name,
  address,
}: {
  details: RegisterDetails
  name: string | null
  address: string | null
}) {
  const { t } = useTranslation()
  const format = useFormat()
  return (
    <div className="flex w-full flex-col gap-2 text-sm">
      {name && <p className="font-medium">{name}</p>}
      {address && <p className="whitespace-pre-line text-muted-foreground">{address}</p>}
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-xs">
        {details.legal_form && (
          <>
            <dt className="text-muted-foreground">{t('checkResult.legalForm')}</dt>
            <dd>{details.legal_form}</dd>
          </>
        )}
        {details.seat && (
          <>
            <dt className="text-muted-foreground">{t('checkResult.seat')}</dt>
            <dd>{details.seat}</dd>
          </>
        )}
        {details.register_number && (
          <>
            <dt className="text-muted-foreground">{t('checkResult.registerNumber')}</dt>
            <dd className="font-mono">FN {details.register_number}</dd>
          </>
        )}
      </dl>
      {details.flags.length > 0 && (
        <ul aria-label={t('checkResult.registerFlags')} className="flex flex-col gap-1">
          {details.flags.map((flag, index) => (
            <li
              key={`${flag.kind}-${index}`}
              className={
                flag.ended
                  ? 'flex items-start gap-1.5 text-xs text-amber-700 dark:text-amber-400'
                  : 'flex items-start gap-1.5 text-xs text-destructive'
              }
            >
              {flag.ended ? (
                <TriangleAlertIcon aria-hidden className="mt-0.5 size-3 shrink-0" />
              ) : (
                <CircleXIcon aria-hidden className="mt-0.5 size-3 shrink-0" />
              )}
              <span>
                <span className="font-medium">{sentenceCase(flag.label)}</span>
                {flag.ended && ` ${t('checkResult.ended')}`}
                {flag.text && flag.text !== flag.label && <>: {flag.text}</>}
                {flag.date && <> · {registerDay(flag.date, format)}</>}
              </span>
            </li>
          ))}
        </ul>
      )}
      {details.persons.length > 0 && (
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted-foreground">{t('checkResult.persons')}</p>
          <ul className="flex flex-col gap-0.5 text-xs">
            {details.persons.map((person, index) => (
              <li key={`${person.name ?? ''}-${index}`}>
                <span className="font-medium">{person.name ?? t('checkResult.nameNotGiven')}</span>
                <span className="text-muted-foreground">
                  {' '}
                  · {roleText(person.role)}
                  {person.since && <> · {t('checkResult.since', { date: registerDay(person.since, format) })}</>}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

const STATE_STYLES: Record<Licence['state'], string> = {
  active: 'text-emerald-700 dark:text-emerald-400',
  suspended: 'text-amber-700 dark:text-amber-400',
  ended: 'text-muted-foreground',
  unknown: 'text-amber-700 dark:text-amber-400',
}

/** Every GISA licence with trade, number, status, start date and the responsible person. */
function LicenceList({ licences }: { licences: Licence[] }) {
  const { t } = useTranslation()
  const format = useFormat()
  return (
    <ul aria-label={t('checkResult.licences')} className="flex w-full flex-col divide-y text-sm">
      {licences.map((licence, index) => (
        <li key={licence.gisa_number ?? index} className="flex flex-col gap-0.5 py-2 first:pt-1 last:pb-0">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3">
            <span className="font-medium">{licence.trade ?? t('checkResult.licence')}</span>
            <span className={`text-xs font-medium ${STATE_STYLES[licence.state]}`}>
              {licenceStateLabel(licence.state)}
              {licence.state === 'ended' && licence.end && ` ${registerDay(licence.end, format)}`}
              {licence.state === 'suspended' &&
                licence.suspended_since &&
                ` ${t('checkResult.since', { date: registerDay(licence.suspended_since, format) })}`}
            </span>
          </div>
          <p className="text-xs text-muted-foreground">
            {licence.gisa_number && (
              <>
                GISA <span className="font-mono">{licence.gisa_number}</span>
              </>
            )}
            {licence.start && <> · {t('checkResult.since', { date: registerDay(licence.start, format) })}</>}
            {licence.authority && <> · {licence.authority}</>}
          </p>
          {licence.location && <p className="text-xs text-muted-foreground">{licence.location}</p>}
          <p className="text-xs">
            <span className="text-muted-foreground">{t('checkResult.responsiblePerson')} </span>
            {licence.manager_name ? (
              <>
                {licence.manager_name}
                {licence.manager_since && (
                  <span className="text-muted-foreground">
                    {' '}
                    ({t('checkResult.since', { date: registerDay(licence.manager_since, format) })})
                  </span>
                )}
              </>
            ) : (
              <span className="text-muted-foreground">{t('checkResult.noManager')}</span>
            )}
          </p>
        </li>
      ))}
    </ul>
  )
}
