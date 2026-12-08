import { useEffect, useId, useState } from 'react'
import { HistoryIcon, XIcon } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'

import type { OverallLevel } from '@/api/check-runs'
import { ApiError } from '@/api/client'
import { listHistory, listHistoryUsers, type HistoryItem, type HistoryUser } from '@/api/history'
import { getPartner } from '@/api/partners'
import { OverallBadge } from '@/components/overall-result'
import { PageHeader } from '@/components/page-header'
import { Alert, AlertAction, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { levelShort } from '@/lib/overall-result'
import { useTranslation } from 'react-i18next'
import { useFormat } from '@/i18n/format'
import i18n from '@/i18n'

const SEARCH_DELAY_MS = 300
const PAGE_SIZE = 20
// The backend finishes every run within 30 s.
const RUNNING_RELOAD_MS = 3000
const LEVELS: OverallLevel[] = ['GREEN', 'YELLOW', 'RED']

type LoadState = { status: 'loading' } | { status: 'ready' } | { status: 'error'; message: string }

/**
 * S6.2: every check run of the organisation, newest first, with filters.
 * The filters live in the address (e.g. /checks?partner_id=…), so a filtered list can be
 * bookmarked, and the partner page links to the partner's own history.
 */
export function HistoryPage() {
  const id = useId()
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const partnerId = params.get('partner_id') ?? ''
  const partner = params.get('partner') ?? ''
  const identifier = params.get('identifier') ?? ''
  const from = params.get('from') ?? ''
  const to = params.get('to') ?? ''
  const overall = params.get('overall') ?? ''
  const startedBy = params.get('user') ?? ''
  const page = Math.max(1, Number(params.get('page')) || 1)

  // Typing changes the address only after a short pause (one request, not one per key).
  const [partnerInput, setPartnerInput] = useState(partner)
  const [identifierInput, setIdentifierInput] = useState(identifier)
  const [items, setItems] = useState<HistoryItem[]>([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(0)
  const [loadState, setLoadState] = useState<LoadState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)
  const [users, setUsers] = useState<HistoryUser[]>([])
  const [partnerName, setPartnerName] = useState('')

  function update(changes: Record<string, string>, resetPage = true) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current)
        for (const [name, value] of Object.entries(changes)) {
          if (value) next.set(name, value)
          else next.delete(name)
        }
        if (resetPage && !('page' in changes)) next.delete('page')
        return next
      },
      { replace: true },
    )
  }

  useEffect(() => {
    if (partnerInput === partner && identifierInput === identifier) return
    const timer = window.setTimeout(
      () => update({ partner: partnerInput.trim(), identifier: identifierInput.trim() }),
      SEARCH_DELAY_MS,
    )
    return () => window.clearTimeout(timer)
    // update only changes the address; it does not need to restart the timer.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [partnerInput, identifierInput, partner, identifier])

  const rangeInvalid = Boolean(from && to && from > to)

  useEffect(() => {
    // The inline message explains it; the backend would only refuse the same range again.
    if (rangeInvalid) return
    const controller = new AbortController()
    setLoadState({ status: 'loading' })
    listHistory(
      {
        partnerId,
        partner,
        identifier,
        from,
        to,
        overall: LEVELS.includes(overall as OverallLevel) ? [overall as OverallLevel] : [],
        startedBy,
        page,
        pageSize: PAGE_SIZE,
      },
      controller.signal,
    )
      .then((result) => {
        if (controller.signal.aborted) return
        if (result.total_pages > 0 && page > result.total_pages) {
          update({ page: String(result.total_pages) }, false)
          return
        }
        setItems(result.items)
        setTotal(result.total)
        setTotalPages(result.total_pages)
        setLoadState({ status: 'ready' })
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setLoadState({
          status: 'error',
          message: error instanceof ApiError ? error.message : t('history.loadFailed'),
        })
      })
    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [partnerId, partner, identifier, from, to, overall, startedBy, page, reloadKey, rangeInvalid])

  // A run on this page is still running: load the page again until it has its result.
  const hasRunning = loadState.status === 'ready' && items.some((item) => item.status === 'running')
  useEffect(() => {
    if (!hasRunning) return
    const timer = window.setTimeout(() => setReloadKey((key) => key + 1), RUNNING_RELOAD_MS)
    return () => window.clearTimeout(timer)
  }, [hasRunning, items])

  useEffect(() => {
    listHistoryUsers()
      .then(setUsers)
      .catch(() => setUsers([])) // The list still works; only the user filter is empty.
  }, [])

  useEffect(() => {
    if (!partnerId) {
      setPartnerName('')
      return
    }
    let cancelled = false
    getPartner(partnerId)
      .then((found) => {
        if (!cancelled) setPartnerName(found.company_name || found.vat_number || `FN ${found.company_register_number ?? ''}`)
      })
      .catch(() => !cancelled && setPartnerName(i18n.t('history.thisPartner')))
    return () => {
      cancelled = true
    }
  }, [partnerId])

  const filtered = Boolean(partnerId || partner || identifier || from || to || overall || startedBy)

  function clearFilters() {
    setPartnerInput('')
    setIdentifierInput('')
    setParams(new URLSearchParams(), { replace: true })
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('history.title')}
        description={t('history.description')}
      />

      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('history.runs')}</h2>
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {partnerId && (
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span>
                {t('history.of')} <span className="font-medium">{partnerName || '…'}</span>
              </span>
              <Button variant="ghost" size="sm" onClick={() => update({ partner_id: '' })}>
                <XIcon data-icon="inline-start" />
                {t('history.showAll')}
              </Button>
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            {!partnerId && (
              <Field>
                <FieldLabel htmlFor={`${id}-partner`}>{t('checkPage.partner')}</FieldLabel>
                <Input
                  id={`${id}-partner`}
                  type="search"
                  placeholder={t('history.partnerPlaceholder')}
                  value={partnerInput}
                  onChange={(event) => setPartnerInput(event.target.value)}
                />
              </Field>
            )}
            {!partnerId && (
              <Field>
                <FieldLabel htmlFor={`${id}-identifier`}>{t('history.identifier')}</FieldLabel>
                <Input
                  id={`${id}-identifier`}
                  type="search"
                  placeholder={t('history.identifierPlaceholder')}
                  value={identifierInput}
                  onChange={(event) => setIdentifierInput(event.target.value)}
                />
              </Field>
            )}
            <Field>
              <FieldLabel htmlFor={`${id}-from`}>{t('history.from')}</FieldLabel>
              <Input
                id={`${id}-from`}
                type="date"
                value={from}
                max={to || undefined}
                aria-invalid={rangeInvalid || undefined}
                onChange={(event) => update({ from: event.target.value })}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor={`${id}-to`}>{t('history.to')}</FieldLabel>
              <Input
                id={`${id}-to`}
                type="date"
                value={to}
                min={from || undefined}
                aria-invalid={rangeInvalid || undefined}
                onChange={(event) => update({ to: event.target.value })}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor={`${id}-overall`}>{t('overall.title')}</FieldLabel>
              <NativeSelect
                id={`${id}-overall`}
                className="w-full"
                value={overall}
                onChange={(event) => update({ overall: event.target.value })}
              >
                <NativeSelectOption value="">{t('history.allResults')}</NativeSelectOption>
                {LEVELS.map((level) => (
                  <NativeSelectOption key={level} value={level}>
                    {levelShort(level)}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            </Field>
            <Field>
              <FieldLabel htmlFor={`${id}-user`}>{t('history.checkedBy')}</FieldLabel>
              <NativeSelect
                id={`${id}-user`}
                className="w-full"
                value={startedBy}
                onChange={(event) => update({ user: event.target.value })}
              >
                <NativeSelectOption value="">{t('history.everyone')}</NativeSelectOption>
                {users.map((user) => (
                  <NativeSelectOption key={user.id} value={user.id}>
                    {user.name ?? t('history.unknownUser')}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            </Field>
          </div>

          {rangeInvalid && (
            <p role="alert" className="text-sm text-destructive">
              {t('history.rangeInvalid')}
            </p>
          )}

          {filtered && (
            <div>
              <Button variant="outline" size="sm" onClick={clearFilters}>
                {t('history.clearFilters')}
              </Button>
            </div>
          )}

          {!rangeInvalid && loadState.status === 'error' && (
            <Alert variant="destructive">
              <AlertTitle>{t('history.loadFailedTitle')}</AlertTitle>
              <AlertDescription>{loadState.message}</AlertDescription>
              <AlertAction>
                <Button variant="outline" size="sm" onClick={() => setReloadKey((key) => key + 1)}>
                  {t('common.tryAgain')}
                </Button>
              </AlertAction>
            </Alert>
          )}

          {!rangeInvalid && loadState.status === 'loading' && items.length === 0 && (
            <div className="flex flex-col gap-2" role="status" aria-label={t('history.loading')}>
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          )}

          {!rangeInvalid && loadState.status === 'ready' && items.length === 0 && (
            <Empty className="border">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <HistoryIcon />
                </EmptyMedia>
                <EmptyTitle>{filtered ? t('history.empty.filteredTitle') : t('history.empty.title')}</EmptyTitle>
                <EmptyDescription>
                  {filtered
                    ? t('history.empty.filtered')
                    : t('history.empty.none')}
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          )}

          {!rangeInvalid && items.length > 0 && loadState.status !== 'error' && (
            <>
              <Table aria-busy={loadState.status === 'loading'}>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t('history.checked')}</TableHead>
                    <TableHead>{t('checkPage.partner')}</TableHead>
                    <TableHead>{t('overall.title')}</TableHead>
                    <TableHead className="max-md:hidden">{t('history.checkedBy')}</TableHead>
                    <TableHead className="text-right">
                      <span className="sr-only">{t('history.open')}</span>
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {items.map((item) => (
                    <HistoryRow key={item.id} item={item} />
                  ))}
                </TableBody>
              </Table>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="flex items-center gap-2 text-sm text-muted-foreground" aria-live="polite">
                  {loadState.status === 'loading' && <Spinner />}
                  {totalPages > 1 ? t('history.page', { page, pages: totalPages, count: total }) : t('history.count', { count: total })}
                </p>
                {totalPages > 1 && (
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => update({ page: page - 1 > 1 ? String(page - 1) : '' }, false)}
                    >
                      {t('partners.previous')}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page >= totalPages}
                      onClick={() => update({ page: String(page + 1) }, false)}
                    >
                      {t('partners.next')}
                    </Button>
                  </div>
                )}
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function HistoryRow({ item }: { item: HistoryItem }) {
  const { t } = useTranslation()
  const format = useFormat()
  const identifiers = [item.vat_number, item.company_register_number && `FN ${item.company_register_number}`].filter(
    Boolean,
  )
  return (
    <TableRow>
      <TableCell className="align-top whitespace-normal">
        <time dateTime={item.started_at}>{format.dateTime(item.started_at)}</time>
      </TableCell>
      <TableCell className="min-w-40 align-top whitespace-normal">
        <Link to={`/partners/${item.partner_id}`} viewTransition className="font-medium hover:underline">
          {item.company_name || identifiers[0] || t('checkPage.partner')}
        </Link>
        {identifiers.length > 0 && <p className="font-mono text-xs text-muted-foreground">{identifiers.join(' · ')}</p>}
        {item.partner_archived && (
          <Badge variant="secondary" className="mt-1">
            {t('partner.archived')}
          </Badge>
        )}
      </TableCell>
      <TableCell className="align-top">
        {item.overall_level && item.overall_summary ? (
          <div className="flex flex-col items-start gap-1">
            <OverallBadge overall={{ level: item.overall_level, summary: item.overall_summary }} runId={item.id} />
            {item.status === 'incomplete' && <span className="text-xs text-muted-foreground">{t('history.incomplete')}</span>}
          </div>
        ) : (
          <span className="flex items-center gap-2 text-sm text-muted-foreground">
            <Spinner />
            {t('history.running')}
          </span>
        )}
      </TableCell>
      <TableCell className="align-top max-md:hidden">{item.started_by_name ?? t('history.unknownUser')}</TableCell>
      <TableCell className="text-right align-top">
        <Button variant="outline" size="sm" nativeButton={false} render={<Link to={`/checks/${item.id}`} viewTransition />}>
          {t('history.open')}
        </Button>
      </TableCell>
    </TableRow>
  )
}
