import { request, requestFile } from './client'
import type { CheckResult, CheckStatus } from './partners'

/** running -> complete (every source answered) or incomplete (a source failed or was too late). */
export type CheckRunStatus = 'running' | 'complete' | 'incomplete'

/** A source whose status is not the same as in the partner's previous run (S5.3). */
export type RunChange = {
  source: string
  previous_status: CheckStatus
  status: CheckStatus
}

/** Overall traffic light of a finished run (S5.2, backend docs/overall-result.md). */
export type OverallLevel = 'GREEN' | 'YELLOW' | 'RED'

/** What one source contributes to the overall result. */
export type OverallReason = {
  source: string
  /** null: the source gave no result at all. */
  status: CheckStatus | null
  level: OverallLevel
}

export type OverallResult = {
  level: OverallLevel
  /** Why, in one to three sentences. */
  summary: string
  /** Every source of the run, in the run's order. */
  reasons: OverallReason[]
  /** Sources that apply to the partner but are not set up on the server, e.g. ["FIRMENBUCH"]. */
  not_checked: string[]
  /** The result is information only; the decision stays with the customer. */
  disclaimer: string
}

/** One click on "Check": all sources asked for one partner (backend docs/check-runs.md). */
export type CheckRun = {
  id: string
  partner_id: string
  status: CheckRunStatus
  /** Every source of the run, e.g. ["VIES", "BMF", "HFU"]; without a result it is still waiting. */
  sources: string[]
  person_warnings?: {
  person: string
  role: string
  source: string
  status: string
  reason: string
}[]
  started_at: string
  finished_at: string | null
  /** Who started the run, by name at that time; null for older runs. */
  started_by_name?: string | null
  results: CheckResult[]
  /** GREEN, YELLOW or RED with the reasons; null while the run is running. */
  overall: OverallResult | null
  /** The partner's previous finished run; null for the first run (and while running). */
  previous_run_id: string | null
  /** Sources whose status changed since that run; empty while running. */
  changes: RunChange[]
  /** Trades the job needs, chosen at the start (S4.7); empty if none were chosen. */
  required_trades?: string[]
  /** Held / missing / unknown for each required trade, from the GISA result. */
  required_licences?: RequiredLicence[]
}

/** One required trade compared with the partner's GISA licences (S4.7). */
export type RequiredLicence = {
  trade: string
  /** German name, e.g. "Baumeister". */
  name: string
  /** English label, e.g. "Master builder". */
  label: string
  state: 'held' | 'missing' | 'unknown'
  /** Why, in one sentence. */
  explanation: string
  licences: { gisa_number: string | null; trade: string | null; state: string | null }[]
}

export type StartOptions = {
  /** Trade ids from GET /trades. */
  requiredTrades?: string[]
}

/** Start all checks of a partner. The backend answers at once (202); poll for the results. */
export function startCheckRun(partnerId: string, options: StartOptions = {}): Promise<CheckRun> {
  const trades = options.requiredTrades ?? []
  return request<CheckRun>(`/partners/${encodeURIComponent(partnerId)}/runs`, {
    method: 'POST',
    ...(trades.length ? { body: JSON.stringify({ required_trades: trades }) } : {}),
  })
}

export type NewCheck = {
  vatNumber?: string
  companyRegisterNumber?: string
  companyName?: string
  requiredTrades?: string[]
}

/** The answer of the Check API (POST /checks): the partner is found or added, the run started. */
export type StartedCheck = {
  check_id: string
  partner_id: string
  status: CheckRunStatus
  /** True when this request added the partner. */
  partner_created: boolean
  run: CheckRun
}

/**
 * Check a partner by its numbers (S7.2 Check API): a known partner of the organisation is
 * found by its VAT or company register number, a new one is added, then all checks start.
 */
export function startCheck({ vatNumber, companyRegisterNumber, companyName, requiredTrades }: NewCheck): Promise<StartedCheck> {
  return request<StartedCheck>('/checks', {
    method: 'POST',
    body: JSON.stringify({
      vat_number: vatNumber || null,
      company_register_number: companyRegisterNumber || null,
      company_name: companyName || null,
      required_trades: requiredTrades ?? [],
    }),
  })
}

export function getCheckRun(runId: string): Promise<CheckRun> {
  return request<CheckRun>(`/runs/${encodeURIComponent(runId)}`)
}

/** Languages of the PDF proof report (S6.3). */
export type ReportLanguage = 'de' | 'en'

/** The PDF proof report of a finished run, made from its stored evidence record (S6.1). */
export function downloadCheckReport(runId: string, language: ReportLanguage): Promise<{ blob: Blob; filename: string }> {
  return requestFile(`/runs/${encodeURIComponent(runId)}/report.pdf?lang=${language}`, 30_000)
}

/** Sources of the run that have no result yet. */
export function waitingSources(run: CheckRun): string[] {
  const answered = new Set(run.results.map((result) => result.source.toUpperCase()))
  return run.sources.filter((source) => !answered.has(source.toUpperCase()))
}

export type WaitOptions = {
  /** Called after every poll, e.g. to show the results that are already there. */
  onProgress?: (run: CheckRun) => void
  intervalMs?: number
  /** The backend finishes every run within 30 s; stop waiting a bit later. */
  timeoutMs?: number
  fetchRun?: (runId: string) => Promise<CheckRun>
  sleep?: (ms: number) => Promise<void>
  now?: () => number
}

/**
 * Poll the run until it is complete or incomplete. Returns the last state, which is still
 * "running" if the run did not finish within timeoutMs.
 */
export async function waitForCheckRun(run: CheckRun, options: WaitOptions = {}): Promise<CheckRun> {
  const {
    onProgress,
    intervalMs = 1000,
    timeoutMs = 45_000,
    fetchRun = getCheckRun,
    sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
    now = () => Date.now(),
  } = options
  const started = now()
  let current = run
  while (current.status === 'running' && now() - started < timeoutMs) {
    await sleep(intervalMs)
    current = await fetchRun(current.id)
    onProgress?.(current)
  }
  return current
}
