import { useEffect, useState } from 'react'
import { HistoryIcon, LockIcon, SearchCheckIcon } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router'

import { getCheckRun, startCheckRun, waitForCheckRun, type CheckRun } from '@/api/check-runs'
import { ApiError, getPartner, type Partner } from '@/api/partners'
import { canStartChecks, useRoles } from '@/auth/roles'
import { CheckNotes } from '@/components/check-notes'
import { Disclaimer, NotCheckedSource, OverallBanner, SourceExplanation } from '@/components/overall-result'
import { vatCountry } from '@/lib/countries'
import { DISCLAIMER } from '@/lib/overall-result'
import { PageHeader } from '@/components/page-header'
import { ReportDownload } from '@/components/report-download'
import { RequiredLicences } from '@/components/required-licences'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

/**
 * S5.2 / S6.2: overall result of one check run, with an explained result per source.
 * Also the detail view of the history: it shows the stored run, read-only.
 */
export function CheckResultPage() {
  const { checkId } = useParams<{ checkId: string }>()
  const navigate = useNavigate()
  const mayCheck = canStartChecks(useRoles())
  const [run, setRun] = useState<CheckRun | null>(null)
  const [partner, setPartner] = useState<Partner | null>(null)
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(false)
  const [startError, setStartError] = useState('')

  async function checkAgain(partnerId: string, requiredTrades: string[] = []) {
    if (starting) return
    setStarting(true)
    setStartError('')
    try {
      // A new run: this one stays as it is in the history.
      // With the same required licences as this run (S4.7).
      const next = await startCheckRun(partnerId, { requiredTrades })
      navigate(`/checks/${next.id}`, { viewTransition: true })
    } catch (err) {
      setStartError(
        `The check could not start: ${err instanceof ApiError ? err.message : 'Something went wrong. Please try again.'}`,
      )
    } finally {
      setStarting(false)
    }
  }

  useEffect(() => {
    if (!checkId) return
    let cancelled = false
    async function load(id: string) {
      try {
        const first = await getCheckRun(id)
        if (cancelled) return
        setRun(first)
        getPartner(first.partner_id)
          .then((found) => !cancelled && setPartner(found))
          .catch(() => undefined) // The result is shown without the partner's name.
        if (first.status === 'running') {
          const finished = await waitForCheckRun(first, { onProgress: (progress) => !cancelled && setRun(progress) })
          if (!cancelled) setRun(finished)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : 'Could not load the result. Please try again.')
      }
    }
    load(checkId)
    return () => {
      cancelled = true
    }
  }, [checkId])

  const partnerName = partner
    ? partner.company_name || partner.vat_number || `FN ${partner.company_register_number ?? ''}`
    : null
  // The partner's country from the VAT prefix (S5.4), e.g. "Germany (DE)".
  const country = vatCountry(partner?.vat_number)

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Check Result"
        description={
          run
            ? `${partnerName ?? 'Partner'}${country ? ` · ${country}` : ''} · checked ${dateFormat.format(new Date(run.started_at))}`
            : 'Overall result and the explained result of every check.'
        }
        actions={
          run && (
            <>
              {/* The proof report exists once the run is finished (its record is written then). */}
              {run.status !== 'running' && <ReportDownload runId={run.id} />}
              <Button
                variant="outline"
                nativeButton={false}
                render={<Link to={`/checks?partner_id=${run.partner_id}`} viewTransition />}
              >
                <HistoryIcon data-icon="inline-start" />
                Partner history
              </Button>
              <Button variant="outline" nativeButton={false} render={<Link to={`/partners/${run.partner_id}`} viewTransition />}>
                Back to partner
              </Button>
              {mayCheck && run.status !== 'running' && partner && !partner.is_archived && (
                <Button disabled={starting} onClick={() => checkAgain(run.partner_id, run.required_trades)}>
                  {starting ? <Spinner data-icon="inline-start" /> : <SearchCheckIcon data-icon="inline-start" />}
                  {starting ? 'Starting…' : 'Check again'}
                </Button>
              )}
            </>
          )
        }
      />

      {error ? (
        <Card>
          <CardContent>
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          </CardContent>
        </Card>
      ) : !run ? (
        <div className="flex flex-col gap-4" role="status" aria-label="Loading the result…">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : (
        <>
          {startError && (
            <p role="alert" className="text-sm text-destructive">
              {startError}
            </p>
          )}
          {run.status !== 'running' && (
            <p className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              <LockIcon className="size-4" aria-hidden="true" />
              Stored result, it cannot be changed.
              {run.finished_at && <> Finished {dateFormat.format(new Date(run.finished_at))}.</>}
              {run.started_by_name && <> Checked by {run.started_by_name}.</>}
              {run.status === 'incomplete' && <> Not every source answered.</>}
            </p>
          )}
          {run.overall ? (
            <OverallBanner overall={run.overall} />
          ) : (
            <p role="status" className="flex items-center gap-2 rounded-xl border p-5 text-sm text-muted-foreground">
              <Spinner />
              The sources are still being asked. The overall result appears when every source has answered.
            </p>
          )}

          <RequiredLicences
            items={run.required_licences ?? []}
            waiting={
              run.status === 'running' &&
              run.sources.includes('GISA') &&
              !run.results.some((result) => result.source.toUpperCase() === 'GISA')
            }
          />

          <section aria-labelledby="sources-title" className="flex flex-col gap-3">
            <h2 id="sources-title" className="font-heading text-lg font-semibold">
              Result of each check
            </h2>
            <ul className="grid gap-3 md:grid-cols-2">
              {run.sources.map((source) => {
                const check = run.results.find((result) => result.source.toUpperCase() === source.toUpperCase())
                if (!check && run.status === 'running') {
                  return (
                    <li key={source} className="flex items-center gap-2 rounded-xl border p-4 text-sm text-muted-foreground">
                      <Spinner />
                      Waiting for {source}…
                    </li>
                  )
                }
                return <SourceExplanation key={source} source={source} check={check} />
              })}
              {run.overall?.not_checked.map((source) => <NotCheckedSource key={source} source={source} />)}
            </ul>
          </section>

          {/* Notes and decisions (S6.4): only on a finished run, next to its stored result. */}
          {run.status !== 'running' && <CheckNotes runId={run.id} mayWrite={mayCheck} />}

          {/* Also while the sources are still being asked (T5.2.4: visible on every result). */}
          <Disclaimer text={run.overall?.disclaimer ?? DISCLAIMER} />
        </>
      )}
    </div>
  )
}
