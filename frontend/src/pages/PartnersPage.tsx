import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { Building2Icon, InfoIcon, PlusIcon, SearchCheckIcon } from 'lucide-react'

import {
  ApiError,
  archivePartner,
  createPartner,
  listArchivedPartners,
  listPartners,
  partnerLabel,
  restorePartner,
  updatePartner,
  type Partner,
} from '@/api/partners'
import {
  startCheckRun,
  waitForCheckRun,
  waitingSources as sourcesWaiting,
  type CheckRun,
  type RunChange,
} from '@/api/check-runs'
import { canStartChecks, useRoles } from '@/auth/roles'
import { ChangedSince } from '@/components/check-changes'
import { CheckResultView } from '@/components/check-result'
import { OverallBadge } from '@/components/overall-result'
import { PageHeader } from '@/components/page-header'
import { labelsFor, sourceName, statusLabel } from '@/lib/check-results'
import { isForeign, vatCountry } from '@/lib/countries'
import { latestOverallOf, levelTitle } from '@/lib/overall-result'
import { Alert, AlertAction, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { useTranslation } from 'react-i18next'
import i18n from '@/i18n'
import { useFormat } from '@/i18n/format'

type LoadState = { status: 'loading' } | { status: 'ready' } | { status: 'error'; message: string }

// Wait this long after the last key press before searching (one request, not one per key).
const SEARCH_DELAY_MS = 300

// Which field of a partner holds the latest result of a source.
const LATEST_FIELD: Record<
  string,
  'latest_vies_check' | 'latest_bmf_check' | 'latest_hfu_check' | 'latest_firmenbuch_check' | 'latest_gisa_check'
> = {
  VIES: 'latest_vies_check',
  BMF: 'latest_bmf_check',
  HFU: 'latest_hfu_check',
  FIRMENBUCH: 'latest_firmenbuch_check',
  GISA: 'latest_gisa_check',
}

/** Any source has a result: the button then says "Check Again". */
function wasChecked(partner: Partner): boolean {
  return Boolean(
    partner.latest_vies_check ||
      partner.latest_bmf_check ||
      partner.latest_hfu_check ||
      partner.latest_firmenbuch_check ||
      partner.latest_gisa_check,
  )
}

function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : i18n.t('common.somethingWrong')
}

export function PartnersPage() {
  const { t } = useTranslation()
  // Reviewers only read: no form and no buttons the API would refuse (SCRUM-248).
  const mayWrite = canStartChecks(useRoles())
  const format = useFormat()
  const [partners, setPartners] = useState<Partner[]>([])
  const [archivedPartners, setArchivedPartners] = useState<Partner[]>([])
  const [loadState, setLoadState] = useState<LoadState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)

  // Search, sorting and pagination apply to active partners.
  // searchInput is what is typed; search is what is asked for (after a short pause).
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [sortBy, setSortBy] = useState('created_at')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  const [totalPartners, setTotalPartners] = useState(0)
  const [totalPages, setTotalPages] = useState(0)

  const [showArchived, setShowArchived] = useState(false)
  const [archivedError, setArchivedError] = useState('')
  const visiblePartners = showArchived ? archivedPartners : partners

  // Edit form state.
  const [editingPartnerId, setEditingPartnerId] = useState<string | null>(null)
  const [editedCompanyName, setEditedCompanyName] = useState('')
  // Missing numbers can be added while editing; numbers that are set stay as they are.
  const [addedVatNumber, setAddedVatNumber] = useState('')
  const [addedRegisterNumber, setAddedRegisterNumber] = useState('')
  const [editError, setEditError] = useState<string | null>(null)
  const [savingEdit, setSavingEdit] = useState(false)

  // Add-partner form state.
  const [vatNumber, setVatNumber] = useState('')
  const [registerNumber, setRegisterNumber] = useState('')
  const [companyName, setCompanyName] = useState('')
  // Errors are shown at the field the backend names (code, message, field).
  const [vatError, setVatError] = useState('')
  const [registerError, setRegisterError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [announcement, setAnnouncement] = useState('')
  const [newPartnerId, setNewPartnerId] = useState<string | null>(null)

  // Check runs: which partners are being checked, their sources without a result yet,
  // and runs that could not start or did not finish.
  const [checkingIds, setCheckingIds] = useState<ReadonlySet<string>>(new Set())
  const [waitingSources, setWaitingSources] = useState<Record<string, string[]>>({})
  // Sources whose status changed in the partner's last run (S5.3), per partner.
  const [changes, setChanges] = useState<Record<string, RunChange[]>>({})
  // The run each partner was just checked in, for its overall result (S5.2).
  const [finishedRuns, setFinishedRuns] = useState<Record<string, CheckRun>>({})
  const [checkErrors, setCheckErrors] = useState<Record<string, string[]>>({})
  const [freshCheckIds, setFreshCheckIds] = useState<ReadonlySet<string>>(new Set())
  const checkingRef = useRef(new Set<string>())

  const inputRef = useRef<HTMLInputElement>(null)
  const registerInputRef = useRef<HTMLInputElement>(null)
  // Blocks a second submit (e.g. a fast double Enter) before React re-renders.
  const submittingRef = useRef(false)

  const inputId = useId()
  const hintId = useId()
  const errorId = useId()
  const registerInputId = useId()
  const registerHintId = useId()
  const registerErrorId = useId()
  const companyNameId = useId()

  // Search after a short pause in typing.
  useEffect(() => {
    if (searchInput === search) return
    const timer = window.setTimeout(() => {
      setSearch(searchInput)
      setPage(1)
    }, SEARCH_DELAY_MS)
    return () => window.clearTimeout(timer)
  }, [searchInput, search])

  // Load the current page of active partners.
  useEffect(() => {
    let cancelled = false
    setLoadState({ status: 'loading' })

    listPartners({ search, page, pageSize, sortBy, sortOrder })
      .then((result) => {
        if (cancelled) return
        // The page is gone (e.g. its last partner was archived): show the last page instead.
        if (result.total_pages > 0 && page > result.total_pages) {
          setPage(result.total_pages)
          return
        }
        setPartners(result.items)
        setTotalPartners(result.total)
        setTotalPages(result.total_pages)
        setLoadState({ status: 'ready' })
      })
      .catch((error: unknown) => {
        if (cancelled) return
        setLoadState({ status: 'error', message: errorMessage(error) })
      })

    return () => {
      cancelled = true
    }
  }, [search, page, pageSize, sortBy, sortOrder, reloadKey])

  // Load archived partners when the archived tab is selected.
  useEffect(() => {
    if (!showArchived) return

    let cancelled = false
    listArchivedPartners()
      .then((result) => {
        if (cancelled) return
        setArchivedPartners(result)
        setArchivedError('')
      })
      .catch((error: unknown) => {
        if (!cancelled) setArchivedError(errorMessage(error))
      })

    return () => {
      cancelled = true
    }
  }, [showArchived, reloadKey])

  function reloadLists() {
    setReloadKey((key) => key + 1)
  }

  function retryLoading() {
    setLoadState({ status: 'loading' })
    reloadLists()
  }

  /** Puts a changed partner into both lists (active and archived). */
  function updateInLists(partnerId: string, change: (partner: Partner) => Partner) {
    const apply = (current: Partner[]) =>
      current.map((item) => (item.id === partnerId ? change(item) : item))
    setPartners(apply)
    setArchivedPartners(apply)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submittingRef.current) return

    const vat = vatNumber.trim()
    const register = registerNumber.trim()

    if (!vat && !register) {
      setVatError(t('partners.numberRequired'))
      setRegisterError('')
      inputRef.current?.focus()
      return
    }

    submittingRef.current = true
    setSubmitting(true)
    setVatError('')
    setRegisterError('')

    let focusTarget = inputRef

    try {
      const partner = await createPartner({
        vatNumber: vat,
        companyRegisterNumber: register,
        companyName: companyName.trim(),
      })

      setNewPartnerId(partner.id)
      setVatNumber('')
      setRegisterNumber('')
      setCompanyName('')
      setPage(1)
      setSearch('')
      setSearchInput('')
      setShowArchived(false)
      reloadLists()
      setAnnouncement(t('partners.added', { partner: partnerLabel(partner) }))
    } catch (error) {
      if (error instanceof ApiError && error.field === 'company_register_number') {
        setRegisterError(error.message)
        focusTarget = registerInputRef
      } else {
        setVatError(errorMessage(error))
      }
    } finally {
      submittingRef.current = false
      setSubmitting(false)
      focusTarget.current?.focus()
    }
  }

  async function handleCheck(partner: Partner) {
    // One check per partner at a time (e.g. a double click).
    if (checkingRef.current.has(partner.id)) return
    checkingRef.current.add(partner.id)
    setCheckingIds(new Set(checkingRef.current))
    setCheckErrors(({ [partner.id]: _old, ...rest }) => rest)
    setChanges(({ [partner.id]: _old, ...rest }) => rest)
    const label = partnerLabel(partner)
    setAnnouncement(t('partners.checkingPartner', { partner: label }))

    const fresh = new Set<string>()
    // Show every result as soon as it is there, and "Checking…" for the sources still asked.
    const show = (run: CheckRun) => {
      for (const result of run.results) {
        const field = LATEST_FIELD[result.source.toUpperCase()]
        if (!field || fresh.has(result.id)) continue
        fresh.add(result.id)
        updateInLists(partner.id, (item) => ({ ...item, [field]: result }))
      }
      setFreshCheckIds(new Set(fresh))
      setWaitingSources((current) => ({
        ...current,
        [partner.id]: run.status === 'running' ? sourcesWaiting(run) : [],
      }))
    }

    let started = false
    try {
      // The backend answers at once and asks all sources in parallel (S5.1).
      const firstRun = await startCheckRun(partner.id)
      started = true
      show(firstRun)
      const run = await waitForCheckRun(firstRun, { onProgress: show })
      const said = run.results.map(
        (result) => `${sourceName(result.source)}: ${statusLabel(result, labelsFor(result.source))}.`,
      )
      if (run.overall) {
        setFinishedRuns((current) => ({ ...current, [partner.id]: run }))
        said.unshift(t('overall.announce', { level: levelTitle(run.overall.level) }))
      }
      if (run.changes.length) {
        setChanges((current) => ({ ...current, [partner.id]: run.changes }))
        said.push(`${t('changes.changedSinceLast', { change: run.changes.map((c) => sourceName(c.source)).join(', ') })}.`)
      }
      if (run.status === 'running') {
        const message = t('checks.takingLonger')
        setCheckErrors((current) => ({ ...current, [partner.id]: [message] }))
        said.push(message)
      }
      setAnnouncement(`${label}: ${said.join(' ')}`)
    } catch (error) {
      // Once the run has started it keeps going even if one status request fails.
      const message = started ? t('checks.lostContact') : t('checks.couldNotStart', { reason: errorMessage(error) })
      setCheckErrors((current) => ({ ...current, [partner.id]: [message] }))
      setAnnouncement(`${label}: ${message}`)
    } finally {
      setWaitingSources(({ [partner.id]: _old, ...rest }) => rest)
      checkingRef.current.delete(partner.id)
      setCheckingIds(new Set(checkingRef.current))
    }
  }

  async function handleArchive(partner: Partner) {
    try {
      await archivePartner(partner.id)
      setAnnouncement(t('partners.archived', { partner: partnerLabel(partner) }))
      reloadLists()
    } catch (error) {
      setAnnouncement(t('partners.archiveFailed', { reason: errorMessage(error) }))
    }
  }

  async function handleRestore(partner: Partner) {
    try {
      await restorePartner(partner.id)
      setAnnouncement(t('partners.restored', { partner: partnerLabel(partner) }))
      reloadLists()
    } catch (error) {
      setAnnouncement(t('partners.restoreFailed', { reason: errorMessage(error) }))
    }
  }

  function startEditing(partner: Partner) {
    setEditingPartnerId(partner.id)
    setEditedCompanyName(partner.company_name ?? '')
    setAddedVatNumber('')
    setAddedRegisterNumber('')
    setEditError(null)
  }

  function stopEditing() {
    setEditingPartnerId(null)
    setEditedCompanyName('')
    setAddedVatNumber('')
    setAddedRegisterNumber('')
    setEditError(null)
  }

  async function handleSaveEdit(partner: Partner) {
    try {
      setSavingEdit(true)
      const updated = await updatePartner(partner.id, {
        companyName: editedCompanyName.trim() || null,
        vatNumber: partner.vat_number ? undefined : addedVatNumber.trim(),
        companyRegisterNumber: partner.company_register_number ? undefined : addedRegisterNumber.trim(),
      })
      // The update answer has no check results: keep the ones already shown.
      updateInLists(partner.id, (item) => ({
        ...updated,
        latest_vies_check: item.latest_vies_check,
        latest_bmf_check: item.latest_bmf_check,
        latest_hfu_check: item.latest_hfu_check,
        latest_firmenbuch_check: item.latest_firmenbuch_check,
        latest_gisa_check: item.latest_gisa_check,
      }))
      stopEditing()
      setAnnouncement(t('partners.updated', { partner: partnerLabel(updated) }))
    } catch (error) {
      // Shown next to the form too: e.g. a wrong or already used number.
      setEditError(errorMessage(error))
      setAnnouncement(t('partners.updateFailed', { reason: errorMessage(error) }))
    } finally {
      setSavingEdit(false)
    }
  }

  function archiveButton(partner: Partner) {
    if (!mayWrite) return null
    return (
      <Button
        variant="outline"
        size="sm"
        onClick={() => (showArchived ? handleRestore(partner) : handleArchive(partner))}
      >
        {showArchived ? t('partners.restore') : t('partners.archive')}
      </Button>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t('partners.title')}
        description={t('partners.description')}
      />

      {mayWrite ? (
      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t('partners.addTitle')}</h2>
          </CardTitle>
          <CardDescription>{t('partners.addHint')}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} noValidate>
            <FieldGroup>
              <div className="grid gap-6 sm:grid-cols-2">
                <Field data-invalid={vatError ? true : undefined}>
                  <FieldLabel htmlFor={inputId}>{t('partner.vatNumber')}</FieldLabel>
                  <Input
                    ref={inputRef}
                    id={inputId}
                    name="vat_number"
                    value={vatNumber}
                    onChange={(event) => {
                      setVatNumber(event.target.value)
                      if (vatError) setVatError('')
                    }}
                    placeholder="ATU12345678…"
                    autoComplete="off"
                    autoCapitalize="characters"
                    spellCheck={false}
                    className="font-mono tracking-wide"
                    aria-invalid={vatError ? true : undefined}
                    aria-describedby={vatError ? `${hintId} ${errorId}` : hintId}
                  />
                  <FieldDescription id={hintId}>
                    {t('partners.vatHint')}
                  </FieldDescription>
                  <FieldError id={errorId}>{vatError}</FieldError>
                </Field>
                <Field data-invalid={registerError ? true : undefined}>
                  <FieldLabel htmlFor={registerInputId}>{t('partners.registerLabel')}</FieldLabel>
                  <Input
                    ref={registerInputRef}
                    id={registerInputId}
                    name="company_register_number"
                    value={registerNumber}
                    onChange={(event) => {
                      setRegisterNumber(event.target.value)
                      if (registerError) setRegisterError('')
                    }}
                    placeholder="FN 123456a…"
                    autoComplete="off"
                    spellCheck={false}
                    className="font-mono tracking-wide"
                    aria-invalid={registerError ? true : undefined}
                    aria-describedby={registerError ? `${registerHintId} ${registerErrorId}` : registerHintId}
                  />
                  <FieldDescription id={registerHintId}>
                    {t('partners.registerHint')}
                  </FieldDescription>
                  <FieldError id={registerErrorId}>{registerError}</FieldError>
                </Field>
                <Field>
                  <FieldLabel htmlFor={companyNameId}>{t('partner.companyName')}</FieldLabel>
                  <Input
                    id={companyNameId}
                    name="company_name"
                    value={companyName}
                    onChange={(event) => setCompanyName(event.target.value)}
                    placeholder={t('partners.companyPlaceholder')}
                    autoComplete="organization"
                  />
                  <FieldDescription>{t('partners.companyHint')}</FieldDescription>
                </Field>
              </div>
              <div>
                <Button type="submit" disabled={submitting} className="max-sm:w-full sm:min-w-32">
                  {submitting ? <Spinner data-icon="inline-start" /> : <PlusIcon data-icon="inline-start" />}
                  {submitting ? t('partners.adding') : t('partners.addTitle')}
                </Button>
              </div>
            </FieldGroup>
          </form>
        </CardContent>
      </Card>
      ) : (
        <Alert>
          <InfoIcon />
          <AlertTitle>{t('newCheck.readOnlyTitle')}</AlertTitle>
          <AlertDescription>{t('partners.readOnly')}</AlertDescription>
        </Alert>
      )}

      <Card aria-busy={loadState.status === 'loading'}>
        <CardHeader>
          <CardTitle>
            <h2>{t('partners.title')}</h2>
          </CardTitle>
          <CardDescription>
            {t('partners.listHint')}
          </CardDescription>
          {loadState.status === 'ready' && (
            <CardAction>
              <Badge variant="secondary" className="tabular-nums">
                {showArchived ? archivedPartners.length : totalPartners}
              </Badge>
            </CardAction>
          )}
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              type="search"
              placeholder={t('partners.searchPlaceholder')}
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              aria-label={t('partners.search')}
              disabled={showArchived}
            />
            <div className="flex gap-2">
              <NativeSelect
                className="w-full"
                value={sortBy}
                onChange={(event) => setSortBy(event.target.value)}
                aria-label={t('partners.sortBy')}
                disabled={showArchived}
              >
                <NativeSelectOption value="created_at">{t('partners.sort.created_at')}</NativeSelectOption>
                <NativeSelectOption value="company_name">{t('partner.companyName')}</NativeSelectOption>
                <NativeSelectOption value="vat_number">{t('partner.vatNumber')}</NativeSelectOption>
                <NativeSelectOption value="company_register_number">{t('partners.sort.register')}</NativeSelectOption>
              </NativeSelect>
              <Button
                variant="outline"
                disabled={showArchived}
                onClick={() => setSortOrder((current) => (current === 'asc' ? 'desc' : 'asc'))}
              >
                {sortOrder === 'asc' ? t('partners.ascending') : t('partners.descending')}
              </Button>
            </div>
          </div>

          <div className="flex gap-2">
            <Button
              variant={showArchived ? 'outline' : 'default'}
              size="sm"
              aria-pressed={!showArchived}
              onClick={() => setShowArchived(false)}
            >
              {t('partners.activeTab')}
            </Button>
            <Button
              variant={showArchived ? 'default' : 'outline'}
              size="sm"
              aria-pressed={showArchived}
              onClick={() => setShowArchived(true)}
            >
              {t('partners.archivedTab')}
            </Button>
          </div>

          {loadState.status === 'loading' && <PartnerListSkeleton />}

          {loadState.status === 'error' && !showArchived && (
            <Alert variant="destructive">
              <AlertTitle>{t('partners.loadFailed')}</AlertTitle>
              <AlertDescription>{loadState.message}</AlertDescription>
              <AlertAction>
                <Button variant="outline" size="sm" onClick={retryLoading}>
                  {t('common.tryAgain')}
                </Button>
              </AlertAction>
            </Alert>
          )}

          {showArchived && archivedError && (
            <Alert variant="destructive">
              <AlertTitle>{t('partners.archivedLoadFailed')}</AlertTitle>
              <AlertDescription>{archivedError}</AlertDescription>
              <AlertAction>
                <Button variant="outline" size="sm" onClick={retryLoading}>
                  {t('common.tryAgain')}
                </Button>
              </AlertAction>
            </Alert>
          )}

          {loadState.status === 'ready' && visiblePartners.length === 0 && !(showArchived && archivedError) && (
            <Empty className="border">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <Building2Icon />
                </EmptyMedia>
                <EmptyTitle>
                  {showArchived ? t('partners.empty.archivedTitle') : search ? t('partners.empty.searchTitle') : t('partners.empty.title')}
                </EmptyTitle>
                <EmptyDescription>
                  {showArchived
                    ? t('partners.empty.archived')
                    : search
                      ? t('partners.empty.search')
                      : t('partners.empty.none')}
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          )}

          {loadState.status === 'ready' && visiblePartners.length > 0 && (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t('checkPage.partner')}</TableHead>
                    <TableHead>{t('partners.columns.vies')}</TableHead>
                    <TableHead>{t('results.sources.bmf')}</TableHead>
                    <TableHead>{t('results.sources.hfu')}</TableHead>
                    <TableHead>Firmenbuch</TableHead>
                    <TableHead>GISA</TableHead>
                    <TableHead className="text-right max-sm:hidden">
                      <span className="sr-only">{t('partners.columns.actions')}</span>
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {visiblePartners.map((partner) => {
                    const check = partner.latest_vies_check
                    const bmfCheck = partner.latest_bmf_check
                    const hfuCheck = partner.latest_hfu_check
                    const registerCheck = partner.latest_firmenbuch_check
                    const gisaCheck = partner.latest_gisa_check
                    const errors = checkErrors[partner.id]
                    const checking = checkingIds.has(partner.id)
                    const waiting = waitingSources[partner.id] ?? []
                    const changed = changes[partner.id] ?? []
                    const latestOverall = latestOverallOf(partner, finishedRuns[partner.id])
                    const viesCompanyName = check?.status === 'OK' ? check.company_name : null
                    const viesAddress = check?.status === 'OK' ? check.address : null

                    return (
                      <TableRow
                        key={partner.id}
                        data-new={partner.id === newPartnerId ? true : undefined}
                        className="data-new:animate-row-enter motion-reduce:data-new:animate-row-highlight"
                      >
                        <TableCell className="align-top">
                          {partner.vat_number && (
                            <div className="font-mono tracking-wide">{partner.vat_number}</div>
                          )}
                          {partner.vat_number && (
                            <div className="text-xs text-muted-foreground">
                              <span className="sr-only">{t('partner.country')} </span>
                              {vatCountry(partner.vat_number)}
                            </div>
                          )}
                          {partner.company_register_number && (
                            <div
                              className={
                                partner.vat_number
                                  ? 'font-mono text-xs tracking-wide text-muted-foreground'
                                  : 'font-mono tracking-wide'
                              }
                            >
                              <span className="sr-only">{t('partner.registerNumber')} </span>
                              FN {partner.company_register_number}
                            </div>
                          )}

                          {editingPartnerId === partner.id ? (
                            <div className="mt-2 flex flex-col gap-2">
                              <Input
                                value={editedCompanyName}
                                onChange={(event) => setEditedCompanyName(event.target.value)}
                                placeholder={t('partner.companyName')}
                                aria-label={t('partners.edit.companyName')}
                              />
                              {!partner.vat_number && (
                                <Input
                                  value={addedVatNumber}
                                  onChange={(event) => setAddedVatNumber(event.target.value)}
                                  placeholder={t('partners.edit.vatPlaceholder')}
                                  aria-label={t('partners.edit.vat')}
                                  className="font-mono"
                                />
                              )}
                              {!partner.company_register_number && (
                                <Input
                                  value={addedRegisterNumber}
                                  onChange={(event) => setAddedRegisterNumber(event.target.value)}
                                  placeholder={t('partners.edit.registerPlaceholder')}
                                  aria-label={t('partners.edit.register')}
                                  className="font-mono"
                                />
                              )}
                              {editError && <p className="text-sm text-destructive">{editError}</p>}
                              <div className="flex gap-2">
                                <Button size="sm" disabled={savingEdit} onClick={() => handleSaveEdit(partner)}>
                                  {savingEdit ? t('common.saving') : t('common.save')}
                                </Button>
                                <Button
                                  size="sm"
                                  variant="outline"
                                  disabled={savingEdit}
                                  onClick={stopEditing}
                                >
                                  {t('common.cancel')}
                                </Button>
                              </div>
                            </div>
                          ) : (
                            <div className="mt-2 flex flex-col items-start gap-2">
                              {partner.company_name && <div className="text-sm">{partner.company_name}</div>}
                              <div className="text-xs text-muted-foreground tabular-nums">
                                {t('partner.added')}{' '}
                                <time dateTime={partner.created_at}>{format.dateTime(partner.created_at)}</time>
                              </div>
                              <div className="flex flex-wrap items-center gap-2">
                                {mayWrite && (
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => startEditing(partner)}
                                  >
                                    {t('partners.editButton')}
                                  </Button>
                                )}
                                {archiveButton(partner)}
                              </div>
                              <Link
                                to={`/partners/${partner.id}`}
                                viewTransition
                                // S9.3: "View details" alone is the same in every row (WCAG 2.4.4).
                                aria-label={t('partners.viewDetailsOf', {
                                  name: partner.company_name || partner.vat_number || partner.company_register_number,
                                })}
                                className="text-sm font-medium underline underline-offset-4 hover:text-primary"
                              >
                                {t('partners.viewDetails')}
                              </Link>
                            </div>
                          )}

                          {viesCompanyName && (
                            <div
                              className="mt-2 max-w-56 truncate text-xs text-muted-foreground"
                              title={viesCompanyName}
                            >
                              VIES: {viesCompanyName}
                            </div>
                          )}
                          {viesAddress && (
                            <div className="mt-1 max-w-56 whitespace-pre-line text-xs text-muted-foreground">
                              {viesAddress}
                            </div>
                          )}

                          {/* Small screens: no room for an extra column, so the button sits here. */}
                          <CheckButton
                            className="mt-2 sm:hidden"
                            partner={partner}
                            checking={checking}
                            onCheck={handleCheck}
                          />
                          {latestOverall && (
                            <div className="mt-2 sm:hidden">
                              <OverallBadge overall={latestOverall} runId={latestOverall.runId} />
                            </div>
                          )}
                        </TableCell>
                        <TableCell className="min-w-32 align-top whitespace-normal">
                          {waiting.includes('VIES') ? (
                            <WaitingForSource />
                          ) : check ? (
                            <>
                              <CheckResultView
                                check={check}
                                labels={labelsFor('VIES')}
                                fresh={freshCheckIds.has(check.id)}
                              />
                              <ChangedSince changes={changed} source="VIES" />
                            </>
                          ) : partner.vat_number ? (
                            <span className="text-muted-foreground">{t('partners.notCheckedYet')}</span>
                          ) : (
                            <span className="text-muted-foreground">{t('partners.noVatVies')}</span>
                          )}
                          {errors?.map((error) => (
                            <p key={error} className="mt-1 text-xs text-destructive">
                              {error}
                            </p>
                          ))}
                        </TableCell>
                        <TableCell className="min-w-36 align-top whitespace-normal">
                          {waiting.includes('BMF') ? (
                            <WaitingForSource />
                          ) : bmfCheck ? (
                            <>
                              <CheckResultView
                                check={bmfCheck}
                                labels={labelsFor('BMF')}
                                fresh={freshCheckIds.has(bmfCheck.id)}
                              />
                              <ChangedSince changes={changed} source="BMF" />
                            </>
                          ) : (
                            <span className="text-muted-foreground">{t('partners.notCheckedYet')}</span>
                          )}
                        </TableCell>
                        <TableCell className="min-w-36 align-top whitespace-normal">
                          {waiting.includes('HFU') ? (
                            <WaitingForSource />
                          ) : hfuCheck ? (
                            <>
                              <CheckResultView
                                check={hfuCheck}
                                labels={labelsFor('HFU')}
                                fresh={freshCheckIds.has(hfuCheck.id)}
                              />
                              <ChangedSince changes={changed} source="HFU" />
                            </>
                          ) : isForeign(partner.vat_number) ? (
                            <span className="text-muted-foreground">{t('partners.onlyAustrian')}</span>
                          ) : partner.vat_number ? (
                            <span className="text-muted-foreground">{t('partners.notCheckedYet')}</span>
                          ) : (
                            <span className="text-muted-foreground">{t('partners.noVatHfu')}</span>
                          )}
                        </TableCell>
                        <TableCell className="min-w-36 align-top whitespace-normal">
                          {waiting.includes('FIRMENBUCH') ? (
                            <WaitingForSource />
                          ) : registerCheck ? (
                            <>
                              <CheckResultView
                                check={registerCheck}
                                labels={labelsFor('FIRMENBUCH')}
                                fresh={freshCheckIds.has(registerCheck.id)}
                              />
                              <ChangedSince changes={changed} source="FIRMENBUCH" />
                            </>
                          ) : isForeign(partner.vat_number) ? (
                            <span className="text-muted-foreground">{t('partners.onlyAustrian')}</span>
                          ) : partner.company_register_number ? (
                            <span className="text-muted-foreground">{t('partners.notCheckedYet')}</span>
                          ) : (
                            <span className="text-muted-foreground">{t('partners.noFnFirmenbuch')}</span>
                          )}
                        </TableCell>
                        <TableCell className="min-w-36 align-top whitespace-normal">
                          {waiting.includes('GISA') ? (
                            <WaitingForSource />
                          ) : gisaCheck ? (
                            <>
                              <CheckResultView
                                check={gisaCheck}
                                labels={labelsFor('GISA')}
                                fresh={freshCheckIds.has(gisaCheck.id)}
                              />
                              <ChangedSince changes={changed} source="GISA" />
                            </>
                          ) : isForeign(partner.vat_number) ? (
                            <span className="text-muted-foreground">{t('partners.onlyAustrian')}</span>
                          ) : partner.company_register_number ? (
                            <span className="text-muted-foreground">{t('partners.notCheckedYet')}</span>
                          ) : (
                            <span className="text-muted-foreground">{t('partners.noFnGisa')}</span>
                          )}
                        </TableCell>
                        <TableCell className="text-right align-top max-sm:hidden">
                          <CheckButton partner={partner} checking={checking} onCheck={handleCheck} />
                          {latestOverall && (
                            <div className="mt-2 flex justify-end">
                              <OverallBadge overall={latestOverall} runId={latestOverall.runId} />
                            </div>
                          )}
                        </TableCell>
                      </TableRow>
                    )
                  })}
                </TableBody>
              </Table>

              {!showArchived && totalPages > 1 && (
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm text-muted-foreground">
                    {t('partners.page', { page, pages: totalPages, count: totalPartners })}
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => setPage((current) => current - 1)}
                    >
                      {t('partners.previous')}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page >= totalPages}
                      onClick={() => setPage((current) => current + 1)}
                    >
                      {t('partners.next')}
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <p className="sr-only" role="status" aria-live="polite">
        {announcement}
      </p>
    </div>
  )
}

function CheckButton({
  partner,
  checking,
  onCheck,
  className,
}: {
  partner: Partner
  checking: boolean
  onCheck: (partner: Partner) => void
  className?: string
}) {
  const { t } = useTranslation()
  const mayCheck = canStartChecks(useRoles())
  // Archived partners are not checked (the backend answers 404 for them).
  if (partner.is_archived || !mayCheck) return null
  // Every partner can be checked against the BMF list; VIES and the HFU list only with a VAT
  // number, the Firmenbuch and GISA only with a company register number (and once set up).
  // Partners from other EU countries: only VIES and the BMF list (S5.4).
  const sources = isForeign(partner.vat_number)
    ? t('partners.checkSources.foreign')
    : partner.vat_number
      ? t('partners.checkSources.vat')
      : t('partners.checkSources.bmf')
  return (
    <Button
      variant="outline"
      size="sm"
      className={className}
      disabled={checking}
      onClick={() => onCheck(partner)}
    >
      {checking ? <Spinner data-icon="inline-start" /> : <SearchCheckIcon data-icon="inline-start" />}
      {checking ? t('checks.checking') : wasChecked(partner) ? t('checks.checkAgain') : t('checks.check')}
      <span className="sr-only">
        {' '}
        {partnerLabel(partner)} {sources}
      </span>
    </Button>
  )
}

/** A source of a running check that has not answered yet. */
function WaitingForSource() {
  const { t } = useTranslation()
  return (
    <span className="flex items-center gap-2 text-sm text-muted-foreground">
      <Spinner />
      {t('checks.checking')}
    </span>
  )
}

function PartnerListSkeleton() {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-3" role="status" aria-label={t('partners.loading')}>
      {[0, 1, 2].map((row) => (
        <div key={row} className="flex items-center justify-between gap-4">
          <Skeleton className="h-4 w-36" />
          <Skeleton className="h-4 w-28" />
        </div>
      ))}
    </div>
  )
}
