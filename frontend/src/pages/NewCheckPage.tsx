import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { Building2Icon, InfoIcon, SearchCheckIcon, SearchIcon, XIcon } from 'lucide-react'
import { useNavigate } from 'react-router'

import { startCheck } from '@/api/check-runs'
import { ApiError } from '@/api/partners'
import { MIN_SEARCH_LENGTH, searchRegister, type RegisterMatch, type RegisterSearchResult } from '@/api/register-search'
import { listTrades, type Trade } from '@/api/trades'
import { canStartChecks, useRoles } from '@/auth/roles'
import { PageHeader } from '@/components/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
} from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import { cn } from '@/lib/utils'

function message(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.'
}

/**
 * S3.3 + S4.7: check a partner by its numbers, or find it in the company register by name,
 * and say which licences the job needs. Starts all checks at once (Check API, S7.2).
 */
export function NewCheckPage() {
  const id = useId()
  const navigate = useNavigate()
  const mayCheck = canStartChecks(useRoles())

  const [vatNumber, setVatNumber] = useState('')
  const [registerNumber, setRegisterNumber] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [chosen, setChosen] = useState<RegisterMatch | null>(null)

  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [search, setSearch] = useState<RegisterSearchResult | null>(null)
  const [searchError, setSearchError] = useState('')

  const [trades, setTrades] = useState<Trade[] | null>(null)
  const [tradesError, setTradesError] = useState('')
  const [required, setRequired] = useState<string[]>([])

  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const resultsRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let cancelled = false
    listTrades()
      .then((found) => !cancelled && setTrades(found))
      .catch((error) => !cancelled && setTradesError(message(error)))
    return () => {
      cancelled = true
    }
  }, [])

  async function handleSearch() {
    const name = query.trim()
    if (name.replace(/[*?%\s]/g, '').length < MIN_SEARCH_LENGTH) {
      setSearchError(`Please enter at least ${MIN_SEARCH_LENGTH} characters of the name.`)
      setSearch(null)
      return
    }
    setSearching(true)
    setSearchError('')
    try {
      const result = await searchRegister(name)
      setSearch(result)
      resultsRef.current?.focus()
    } catch (error) {
      setSearch(null)
      setSearchError(message(error))
    } finally {
      setSearching(false)
    }
  }

  function choose(match: RegisterMatch) {
    // Fills the missing identifiers; the VAT number is not in the register search.
    setChosen(match)
    setRegisterNumber(match.register_number)
    setCompanyName(match.name)
    setFieldErrors({})
    setFormError('')
  }

  function clearChoice() {
    setChosen(null)
    setRegisterNumber('')
    setCompanyName('')
  }

  function toggleTrade(trade: string, on: boolean) {
    setRequired((current) => (on ? [...current, trade] : current.filter((value) => value !== trade)))
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) return
    const vat = vatNumber.trim()
    const register = registerNumber.trim()
    if (!vat && !register) {
      setFormError(
        search?.unclear && !chosen
          ? 'Several companies match the name. Please choose the right one, or enter a number.'
          : 'Please enter a VAT number or a company register number, or find the company by its name.',
      )
      return
    }
    setSubmitting(true)
    setFormError('')
    setFieldErrors({})
    try {
      const started = await startCheck({
        vatNumber: vat,
        companyRegisterNumber: register,
        companyName: companyName.trim(),
        requiredTrades: required,
      })
      navigate(`/checks/${started.check_id}`, { viewTransition: true })
    } catch (error) {
      if (error instanceof ApiError && error.field) {
        setFieldErrors({ [error.field]: error.message })
      } else {
        setFormError(message(error))
      }
      setSubmitting(false)
    }
  }

  const unclear = Boolean(search?.unclear && !chosen)

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="New Check"
        description="Check a business partner against all public sources in one step."
      />

      {!mayCheck && (
        <Alert>
          <InfoIcon />
          <AlertTitle>Read-only access</AlertTitle>
          <AlertDescription>Your role can look at results, but not start checks.</AlertDescription>
        </Alert>
      )}

      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-6">
        <Card>
          <CardHeader>
            <CardTitle>
              <h2>Find the company by name</h2>
            </CardTitle>
            <CardDescription>
              Searches the company register (Firmenbuch). Similar names are common, so you always choose the
              company yourself.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <Field data-invalid={searchError ? true : undefined}>
              <FieldLabel htmlFor={`${id}-query`}>Company name</FieldLabel>
              <div className="flex flex-col gap-2 sm:flex-row">
                <Input
                  id={`${id}-query`}
                  value={query}
                  maxLength={100}
                  placeholder="Muster Bau"
                  aria-invalid={searchError ? true : undefined}
                  onChange={(event) => setQuery(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter') {
                      event.preventDefault()
                      handleSearch()
                    }
                  }}
                />
                <Button type="button" variant="outline" disabled={searching} onClick={handleSearch}>
                  {searching ? <Spinner data-icon="inline-start" /> : <SearchIcon data-icon="inline-start" />}
                  {searching ? 'Searching…' : 'Search register'}
                </Button>
              </div>
              {searchError && <FieldError>{searchError}</FieldError>}
            </Field>

            <div ref={resultsRef} tabIndex={-1} aria-live="polite" className="flex flex-col gap-3 outline-none">
              {search && (
                <>
                  <div className="flex flex-wrap items-center gap-2 text-sm">
                    {unclear && (
                      <Badge variant="outline" className="border-amber-600/40 bg-amber-50 dark:bg-amber-950/40">
                        Unclear
                      </Badge>
                    )}
                    <p className="text-muted-foreground">
                      {search.matches.length === 0
                        ? `No company in the register matches "${search.name}".`
                        : unclear
                          ? `${search.matches.length} companies match "${search.name}". Choose the right one.`
                          : `${search.matches.length} ${search.matches.length === 1 ? 'company matches' : 'companies match'} "${search.name}".`}
                      {search.truncated && ' Only the first ones are shown; type more of the name to narrow it down.'}
                      {search.fake && ' Test data (fake register).'}
                    </p>
                  </div>
                  {search.matches.length > 0 && (
                    <ul className="flex flex-col gap-2" aria-label="Companies in the register">
                      {search.matches.map((match) => {
                        const selected = chosen?.register_number === match.register_number
                        // A deleted company cannot be a new partner: shown for orientation only.
                        const choosable = match.status === 'active'
                        return (
                          <li
                            key={match.register_number}
                            className={cn(
                              'flex flex-col gap-3 rounded-lg border p-3 sm:flex-row sm:items-center sm:justify-between',
                              selected && 'border-primary bg-primary/5',
                            )}
                          >
                            <div className="flex min-w-0 items-start gap-3">
                              <Building2Icon aria-hidden className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                              <div className="flex min-w-0 flex-col gap-0.5">
                                <p className="flex flex-wrap items-center gap-2 text-sm font-medium">
                                  {match.name}
                                  {match.status !== 'active' && (
                                    <Badge variant="destructive">
                                      {match.status === 'deleted' ? 'Deleted' : 'Former entry'}
                                    </Badge>
                                  )}
                                </p>
                                <p className="text-xs text-muted-foreground">
                                  <span className="font-mono">FN {match.register_number}</span>
                                  {match.seat && <> · {match.seat}</>}
                                  {match.legal_form && <> · {match.legal_form}</>}
                                </p>
                              </div>
                            </div>
                            {choosable ? (
                              <Button
                                type="button"
                                size="sm"
                                variant={selected ? 'default' : 'outline'}
                                aria-pressed={selected}
                                aria-label={`Use ${match.name}, FN ${match.register_number}`}
                                onClick={() => choose(match)}
                              >
                                {selected ? 'Chosen' : 'Use this company'}
                              </Button>
                            ) : (
                              <p className="text-xs text-muted-foreground sm:max-w-48 sm:text-right">
                                {match.status === 'deleted'
                                  ? 'Deleted from the register, cannot be chosen.'
                                  : 'Former entry, cannot be chosen.'}
                              </p>
                            )}
                          </li>
                        )
                      })}
                    </ul>
                  )}
                </>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>
              <h2>Partner</h2>
            </CardTitle>
            <CardDescription>
              One number is enough. A partner your organisation already has is found by its number.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <FieldGroup>
              {chosen && (
                <Alert>
                  <Building2Icon />
                  <AlertTitle>From the company register</AlertTitle>
                  <AlertDescription className="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span>
                      {chosen.name}, FN {chosen.register_number}
                      {chosen.seat ? `, ${chosen.seat}` : ''}
                    </span>
                    <Button type="button" variant="link" size="sm" className="h-auto p-0" onClick={clearChoice}>
                      <XIcon data-icon="inline-start" />
                      Remove
                    </Button>
                  </AlertDescription>
                </Alert>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                <Field data-invalid={fieldErrors.vat_number ? true : undefined}>
                  <FieldLabel htmlFor={`${id}-vat`}>VAT number</FieldLabel>
                  <Input
                    id={`${id}-vat`}
                    value={vatNumber}
                    placeholder="ATU12345678"
                    className="font-mono"
                    aria-invalid={fieldErrors.vat_number ? true : undefined}
                    onChange={(event) => setVatNumber(event.target.value)}
                  />
                  {fieldErrors.vat_number && <FieldError>{fieldErrors.vat_number}</FieldError>}
                </Field>
                <Field data-invalid={fieldErrors.company_register_number ? true : undefined}>
                  <FieldLabel htmlFor={`${id}-fn`}>Company register number</FieldLabel>
                  <Input
                    id={`${id}-fn`}
                    value={registerNumber}
                    placeholder="123456a"
                    className="font-mono"
                    aria-invalid={fieldErrors.company_register_number ? true : undefined}
                    onChange={(event) => {
                      setRegisterNumber(event.target.value)
                      setChosen(null)
                    }}
                  />
                  {fieldErrors.company_register_number && <FieldError>{fieldErrors.company_register_number}</FieldError>}
                </Field>
              </div>
              <Field data-invalid={fieldErrors.company_name ? true : undefined}>
                <FieldLabel htmlFor={`${id}-name`}>Company name (optional)</FieldLabel>
                <Input
                  id={`${id}-name`}
                  value={companyName}
                  maxLength={255}
                  onChange={(event) => setCompanyName(event.target.value)}
                />
                <FieldDescription>Saved only when the partner is new.</FieldDescription>
                {fieldErrors.company_name && <FieldError>{fieldErrors.company_name}</FieldError>}
              </Field>
            </FieldGroup>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>
              <h2>Required licences (optional)</h2>
            </CardTitle>
            <CardDescription>
              Choose the trades the job needs. The result shows for each one whether the partner holds an active
              licence in GISA.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {tradesError ? (
              <p role="alert" className="text-sm text-destructive">
                {tradesError}
              </p>
            ) : !trades ? (
              <p className="flex items-center gap-2 text-sm text-muted-foreground">
                <Spinner /> Loading the trades…
              </p>
            ) : (
              <FieldSet>
                <FieldLegend className="sr-only">Required licences</FieldLegend>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {trades.map((trade) => (
                    <Field key={trade.id} orientation="horizontal">
                      <Checkbox
                        id={`${id}-${trade.id}`}
                        checked={required.includes(trade.id)}
                        onCheckedChange={(checked) => toggleTrade(trade.id, checked === true)}
                      />
                      <FieldLabel htmlFor={`${id}-${trade.id}`} className="flex-col items-start gap-0 font-normal">
                        <span>{trade.name}</span>
                        <span className="text-xs text-muted-foreground">{trade.label}</span>
                      </FieldLabel>
                    </Field>
                  ))}
                </div>
                {fieldErrors.required_trades && <FieldError>{fieldErrors.required_trades}</FieldError>}
              </FieldSet>
            )}
          </CardContent>
          <CardFooter className="flex-col items-stretch gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p role="alert" className="text-sm text-destructive">
              {formError}
            </p>
            <Button type="submit" disabled={!mayCheck || submitting}>
              {submitting ? <Spinner data-icon="inline-start" /> : <SearchCheckIcon data-icon="inline-start" />}
              {submitting ? 'Starting…' : 'Run check'}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  )
}
