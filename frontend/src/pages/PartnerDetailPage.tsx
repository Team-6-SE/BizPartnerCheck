import { useEffect, useState, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { HistoryIcon, SearchCheckIcon } from 'lucide-react'

import { startCheckRun, waitForCheckRun, waitingSources, type CheckRun, type RunChange } from '@/api/check-runs'
import { ApiError, getPartner, listPartnerChecks, type CheckResult, type Partner } from '@/api/partners'
import { ChangedSince, RunChangesSummary } from '@/components/check-changes'
import { CheckResultView } from '@/components/check-result'
import { Disclaimer, OverallBanner } from '@/components/overall-result'
import { PageHeader } from '@/components/page-header'
import { Badge } from '@/components/ui/badge'
import { canStartChecks, useRoles } from '@/auth/roles'
import { Button } from '@/components/ui/button'
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { sourceName } from '@/lib/check-results'
import { isForeign, vatCountry } from '@/lib/countries'
import { useTranslation } from 'react-i18next'
import { useFormat } from '@/i18n/format'
import i18n from '@/i18n'

export function PartnerDetailPage() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const mayCheck = canStartChecks(useRoles())
  const format = useFormat()
  const { partnerId } = useParams<{ partnerId: string }>()

  const [partner, setPartner] = useState<Partner | null>(null)
  const [checks, setChecks] = useState<CheckResult[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Re-run (S5.3): sources still being asked, what changed since the previous run
  // (null until a run finished, or if there was no previous run), and run errors.
  const [checking, setChecking] = useState(false)
  const [waiting, setWaiting] = useState<string[]>([])
  const [changes, setChanges] = useState<RunChange[] | null>(null)
  const [checkError, setCheckError] = useState('')
  // The run just finished, for its overall result (S5.2).
  const [finishedRun, setFinishedRun] = useState<CheckRun | null>(null)

  useEffect(() => {
    if (!partnerId) {
      setError(i18n.t('partner.noId'))
      setLoading(false)
      return
    }
    const id = partnerId

    let cancelled = false

    async function loadDetails() {
      setLoading(true)
      setError('')

      try {
        const [partnerResult, checkResults] = await Promise.all([getPartner(id), listPartnerChecks(id)])

        if (cancelled) return

        setPartner(partnerResult)
        setChecks(checkResults)
      } catch (err) {
        if (cancelled) return

        setError(err instanceof ApiError ? err.message : i18n.t('partner.loadFailed'))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadDetails()

    return () => {
      cancelled = true
    }
  }, [partnerId])

  async function handleCheck(current: Partner) {
    if (checking) return
    setChecking(true)
    setChanges(null)
    setCheckError('')
    setFinishedRun(null)
    let started = false
    try {
      // A re-run is a new run: earlier results stay unchanged in the history below.
      const firstRun = await startCheckRun(current.id)
      started = true
      setWaiting(waitingSources(firstRun))
      const run = await waitForCheckRun(firstRun, {
        onProgress: (progress) => setWaiting(progress.status === 'running' ? waitingSources(progress) : []),
      })
      if (run.status === 'running') {
        setCheckError(t('checks.takingLonger'))
      } else {
        setFinishedRun(run)
        if (run.previous_run_id) setChanges(run.changes)
      }
      const [partnerResult, checkResults] = await Promise.all([getPartner(current.id), listPartnerChecks(current.id)])
      setPartner(partnerResult)
      setChecks(checkResults)
    } catch (err) {
      // Once the run has started it keeps going even if one status request fails.
      setCheckError(
        started
          ? t('checks.lostContact')
          : t('checks.couldNotStart', { reason: err instanceof ApiError ? err.message : t('common.somethingWrong') }),
      )
    } finally {
      setWaiting([])
      setChecking(false)
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col gap-6" role="status" aria-label={t('partner.loading')}>
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (error || !partner) {
    return (
      <div className="flex flex-col gap-6">
        <PageHeader title={t('partner.title')} description={t('partner.description')} />

        <Card>
          <CardContent className="pt-6">
            <p role="alert" className="text-sm text-destructive">
              {error || t('partner.notFound')}
            </p>

            <Button variant="outline" className="mt-4" onClick={() => navigate('/partners', { viewTransition: true })}>
              {t('partner.backToList')}
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={partner.company_name || partner.vat_number || `FN ${partner.company_register_number ?? ''}`}
        description={t('partner.storedDescription')}
      />

      <div>
        <Button variant="outline" size="sm" onClick={() => navigate('/partners', { viewTransition: true })}>
          {t('partner.backToList')}
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('partner.companyInformation')}</h2>
          </CardTitle>
          <CardDescription>{t('partner.companyInformationHint')}</CardDescription>
        </CardHeader>

        <CardContent>
          <dl className="grid gap-4 sm:grid-cols-2">
            <Detail label={t('partner.companyName')}>{partner.company_name || t('common.notProvided')}</Detail>
            <Detail label={t('partner.vatNumber')} mono>
              {partner.vat_number || t('common.notProvided')}
            </Detail>
            <Detail label={t('partner.country')}>
              {vatCountry(partner.vat_number) ??
                (partner.company_register_number ? vatCountry('AT') : t('partner.countryUnknown'))}
              {isForeign(partner.vat_number) && (
                <span className="block text-xs font-normal text-muted-foreground">
                  {t('partner.foreignHint')}
                </span>
              )}
            </Detail>
            <Detail label={t('partner.registerNumber')} mono>
              {partner.company_register_number ? `FN ${partner.company_register_number}` : t('common.notProvided')}
            </Detail>
            <Detail label={t('partner.status')}>
              <Badge variant={partner.is_archived ? 'secondary' : 'outline'}>
                {partner.is_archived ? t('partner.archived') : t('partner.active')}
              </Badge>
            </Detail>
            <Detail label={t('partner.added')}>{format.dateTime(partner.created_at)}</Detail>
            <Detail label={t('partner.lastUpdated')}>
              {partner.updated_at ? format.dateTime(partner.updated_at) : t('common.notAvailable')}
            </Detail>
          </dl>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('partner.latestResults')}</h2>
          </CardTitle>
          <CardDescription>{t('partner.latestResultsHint')}</CardDescription>
          {!partner.is_archived && mayCheck && (
            <CardAction>
              <Button variant="outline" size="sm" disabled={checking} onClick={() => handleCheck(partner)}>
                {checking ? <Spinner data-icon="inline-start" /> : <SearchCheckIcon data-icon="inline-start" />}
                {checking
                  ? t('checks.checking')
                  : partner.latest_vies_check ||
                      partner.latest_bmf_check ||
                      partner.latest_hfu_check ||
                      partner.latest_firmenbuch_check ||
                      partner.latest_gisa_check
                    ? t('checks.checkAgain')
                    : t('checks.check')}
              </Button>
            </CardAction>
          )}
        </CardHeader>

        {finishedRun?.overall && !checkError && (
          <CardContent className="flex flex-col gap-3 pb-0">
            <OverallBanner overall={finishedRun.overall} />
            <Disclaimer text={finishedRun.overall.disclaimer} />
            <div>
              <Button
                variant="outline"
                size="sm"
                nativeButton={false}
                render={<Link to={`/checks/${finishedRun.id}`} viewTransition />}
              >
                {t('partner.openFullResult')}
              </Button>
            </div>
          </CardContent>
        )}

        {(changes || checkError) && (
          <CardContent className="pb-0" role="status" aria-live="polite">
            {checkError ? <p className="text-sm text-destructive">{checkError}</p> : changes && <RunChangesSummary changes={changes} />}
          </CardContent>
        )}

        <CardContent className="grid gap-6 sm:grid-cols-2">
          <section aria-label="VIES" className="flex flex-col gap-2">
            <h3 className="text-sm font-medium">{t('partner.sections.vies')}</h3>
            {waiting.includes('VIES') ? (
              <Checking />
            ) : partner.latest_vies_check ? (
              <>
                <CheckResultView check={partner.latest_vies_check} showDetails />
                <ChangedSince changes={changes ?? []} source="VIES" />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">
                {partner.vat_number ? t('partner.notCheckedYet') : t('partner.noVatVies')}
              </p>
            )}
          </section>
          <section aria-label={t('results.sources.bmf')} className="flex flex-col gap-2">
            <h3 className="text-sm font-medium">{t('partner.sections.bmf')}</h3>
            {waiting.includes('BMF') ? (
              <Checking />
            ) : partner.latest_bmf_check ? (
              <>
                <CheckResultView check={partner.latest_bmf_check} />
                <ChangedSince changes={changes ?? []} source="BMF" />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">{t('partner.notCheckedYet')}</p>
            )}
          </section>
          <section aria-label={t('results.sources.hfu')} className="flex flex-col gap-2">
            <h3 className="text-sm font-medium">{t('partner.sections.hfu')}</h3>
            {waiting.includes('HFU') ? (
              <Checking />
            ) : partner.latest_hfu_check ? (
              <>
                <CheckResultView check={partner.latest_hfu_check} />
                <ChangedSince changes={changes ?? []} source="HFU" />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">
                {isForeign(partner.vat_number)
                  ? t('partner.onlyAustrian')
                  : partner.vat_number
                    ? t('partner.notCheckedYet')
                    : t('partner.noVatHfu')}
              </p>
            )}
          </section>
          <section aria-label="Firmenbuch" className="flex flex-col gap-2">
            <h3 className="text-sm font-medium">{t('partner.sections.firmenbuch')}</h3>
            {waiting.includes('FIRMENBUCH') ? (
              <Checking />
            ) : partner.latest_firmenbuch_check ? (
              <>
                <CheckResultView check={partner.latest_firmenbuch_check} showDetails />
                <ChangedSince changes={changes ?? []} source="FIRMENBUCH" />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">
                {isForeign(partner.vat_number)
                  ? t('partner.onlyAustrian')
                  : partner.company_register_number
                    ? t('partner.notCheckedYet')
                    : t('partner.noFnFirmenbuch')}
              </p>
            )}
          </section>
          <section aria-label="GISA" className="flex flex-col gap-2 sm:col-span-2">
            <h3 className="text-sm font-medium">{t('partner.sections.gisa')}</h3>
            {waiting.includes('GISA') ? (
              <Checking />
            ) : partner.latest_gisa_check ? (
              <>
                <CheckResultView check={partner.latest_gisa_check} showDetails />
                <ChangedSince changes={changes ?? []} source="GISA" />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">
                {isForeign(partner.vat_number)
                  ? t('partner.onlyAustrian')
                  : partner.company_register_number
                    ? t('partner.notCheckedYet')
                    : t('partner.noFnGisa')}
              </p>
            )}
          </section>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('partner.history')}</h2>
          </CardTitle>
          <CardDescription>
            {t('partner.historyHint')}
          </CardDescription>
          <CardAction>
            <Button
              variant="outline"
              size="sm"
              nativeButton={false}
              render={<Link to={`/checks?partner_id=${partner.id}`} viewTransition />}
            >
              <HistoryIcon data-icon="inline-start" />
              {t('partner.allRuns')}
            </Button>
          </CardAction>
        </CardHeader>

        <CardContent>
          {checks.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('partner.noChecks')}</p>
          ) : (
            <ol className="flex flex-col divide-y">
              {checks.map((check) => (
                <li key={check.id} className="flex flex-col gap-2 py-4 first:pt-0 last:pb-0">
                  <Badge variant="secondary">{sourceName(check.source)}</Badge>
                  <CheckResultView check={check} showDetails />
                </li>
              ))}
            </ol>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function Checking() {
  const { t } = useTranslation()
  return (
    <span className="flex items-center gap-2 text-sm text-muted-foreground">
      <Spinner />
      {t('checks.checking')}
    </span>
  )
}

function Detail({ label, mono = false, children }: { label: string; mono?: boolean; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className={mono ? 'font-mono' : 'font-medium'}>{children}</dd>
    </div>
  )
}
