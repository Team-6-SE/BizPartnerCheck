/**
 * A signed-in user and a fake backend, so every page can be opened in CI without Keycloak,
 * the API or a database (S9.3). The data is typed with the app's own API types: when an answer
 * changes shape, `npm run test:a11y` fails at its type check instead of testing a stale page.
 */
import type { Page, Route } from '@playwright/test'

import type { CheckRun, StartedCheck } from '../src/api/check-runs'
import type { HistoryPage } from '../src/api/history'
import type { CheckNote } from '../src/api/notes'
import type { Organization } from '../src/api/organization'
import type { CheckResult, Partner, PartnerPage } from '../src/api/partners'
import type { SecurityEventPage } from '../src/api/security'
import type { ApiToken } from '../src/api/tokens'
import type { Trade } from '../src/api/trades'
import type { Member } from '../src/api/users'

export const PARTNER_ID = '7d1c2c4e-0000-4000-8000-000000000001'
export const RUN_ID = '7d1c2c4e-0000-4000-8000-000000000101'
const USER_ID = '7d1c2c4e-0000-4000-8000-0000000000aa'

const AUTHORITY = 'http://localhost:8080/realms/bizpartnercheck'
const CLIENT_ID = 'bizpartnercheck-web'

const NOW = '2026-12-08T09:30:00Z'
const DISCLAIMER =
  'This result is information only. It shows what the official sources said at the time of the check. The decision whether to work with this partner stays with you.'

function base64url(value: object): string {
  return Buffer.from(JSON.stringify(value)).toString('base64url')
}

/** An access token the app can read (roles); never sent to a real server. */
function accessToken(roles: string[]): string {
  const claims = { sub: USER_ID, realm_access: { roles }, exp: 4_102_444_800 }
  return `${base64url({ alg: 'none', typ: 'JWT' })}.${base64url(claims)}.signature`
}

/** Signs in as an org admin: the user oidc-client-ts would store after Keycloak. */
export async function signInAsAdmin(page: Page): Promise<void> {
  const user = {
    id_token: 'a11y',
    access_token: accessToken(['org-admin']),
    token_type: 'Bearer',
    scope: 'openid profile email',
    profile: { sub: USER_ID, name: 'Anna Admin', email: 'anna@example.com', iss: AUTHORITY, aud: CLIENT_ID },
    expires_at: 4_102_444_800,
  }
  await page.addInitScript(
    ({ key, value, seen }) => {
      window.sessionStorage.setItem(key, value)
      // The welcome videos open on a first visit; they have their own test.
      window.localStorage.setItem(seen, '1')
    },
    {
      key: `oidc.user:${AUTHORITY}:${CLIENT_ID}`,
      value: JSON.stringify(user),
      seen: `bizpartnercheck.video-guides.seen.${USER_ID}`,
    },
  )
}

function result(source: string, status: CheckResult['status'], message: string): CheckResult {
  return {
    id: `${source.toLowerCase()}-result`,
    source,
    status,
    checked_at: NOW,
    message,
    company_name: source === 'VIES' ? 'Muster Bau GmbH' : null,
    address: source === 'VIES' ? 'Hauptstraße 1, 3500 Krems' : null,
    consultation_number: null,
    data_as_of: source === 'BMF' || source === 'HFU' ? '2026-12-07T06:00:00Z' : null,
  }
}

const RESULTS: CheckResult[] = [
  result('VIES', 'OK', 'The VAT number is valid.'),
  result('BMF', 'OK', 'The partner is not on the BMF list of fake companies.'),
  result('HFU', 'REVIEW', 'The partner is not on the HFU list. Please check whether it should be.'),
  {
    ...result('FIRMENBUCH', 'OK', 'The company is registered and active.'),
    register_details: {
      found: true,
      register_number: '123456a',
      legal_form: 'GmbH',
      seat: 'Krems',
      flags: [],
      persons: [{ name: 'Maria Muster', role: 'GESCHÄFTSFÜHRER/IN', since: '2019-04-01' }],
    },
  },
]

const PARTNER: Partner = {
  id: PARTNER_ID,
  vat_number: 'ATU12345678',
  company_register_number: '123456a',
  company_name: 'Muster Bau GmbH',
  is_archived: false,
  created_at: '2026-11-02T10:00:00Z',
  latest_vies_check: RESULTS[0],
  latest_bmf_check: RESULTS[1],
  latest_hfu_check: RESULTS[2],
  latest_firmenbuch_check: RESULTS[3],
  latest_gisa_check: null,
  latest_overall: {
    run_id: RUN_ID,
    level: 'YELLOW',
    summary: 'HFU found something a person must review.',
    finished_at: NOW,
  },
}

const RUN: CheckRun = {
  id: RUN_ID,
  partner_id: PARTNER_ID,
  status: 'complete',
  sources: ['VIES', 'BMF', 'HFU', 'FIRMENBUCH'],
  started_at: '2026-12-08T09:29:50Z',
  finished_at: NOW,
  started_by_name: 'Anna Admin',
  results: RESULTS,
  overall: {
    level: 'YELLOW',
    summary: 'HFU found something a person must review.',
    reasons: RESULTS.map((r) => ({ source: r.source, status: r.status, level: r.status === 'OK' ? 'GREEN' : 'YELLOW' })),
    not_checked: ['GISA'],
    disclaimer: DISCLAIMER,
  },
  previous_run_id: null,
  changes: [],
  required_trades: [],
  required_licences: [],
  financial_indicator: {
    state: 'RISK',
    no_data_reason: null,
    explanation: 'The equity ratio is 5.2 % in 2025, below 8 %.',
    statement: {
      fiscal_year: 2025,
      balance_sheet_date: '2025-12-31',
      filed_at: '2026-06-20',
      filing_due_on: '2026-09-30',
      currency: 'EUR',
      equity: 52000,
      total_assets: 1000000,
      equity_ratio_percent: 5.2,
    },
    signals: [{ code: 'LOW_EQUITY_RATIO', explanation: 'The equity ratio is 5.2 % in 2025, below 8 %.' }],
    thresholds: { equity_ratio_min_percent: 8, filing_deadline_months: 9 },
    source: 'FAKE',
    fake: true,
    retrieved_at: NOW,
  },
}

const PARTNERS: PartnerPage = { items: [PARTNER], total: 1, page: 1, page_size: 20, total_pages: 1 }

const HISTORY: HistoryPage = {
  items: [
    {
      id: RUN_ID,
      partner_id: PARTNER_ID,
      company_name: 'Muster Bau GmbH',
      vat_number: 'ATU12345678',
      company_register_number: '123456a',
      partner_archived: false,
      status: 'complete',
      sources: RUN.sources,
      started_at: RUN.started_at,
      finished_at: NOW,
      started_by: USER_ID,
      started_by_name: 'Anna Admin',
      overall_level: 'YELLOW',
      overall_summary: 'HFU found something a person must review.',
    },
  ],
  total: 1,
  page: 1,
  page_size: 20,
  total_pages: 1,
}

const NOTES: CheckNote[] = [
  {
    id: 'note-1',
    run_id: RUN_ID,
    decision: 'APPROVED',
    text: 'HFU checked by phone with the partner.',
    author: { type: 'user', id: USER_ID, name: 'Anna Admin', email: 'anna@example.com' },
    created_at: NOW,
  },
]

const ORGANIZATION: Organization = { id: 'org-1', name: 'Beispiel Handel GmbH', vat_number: 'ATU87654321', retention_years: 7 }

const TRADES: Trade[] = [
  { id: 'baumeister', name: 'Baumeister', label: 'Master builder' },
  { id: 'elektrotechnik', name: 'Elektrotechnik', label: 'Electrical engineering' },
]

const MEMBERS: Member[] = [
  { id: USER_ID, email: 'anna@example.com', name: 'Anna Admin', role: 'org-admin', enabled: true, email_verified: true },
  { id: 'user-2', email: 'ben@example.com', name: 'Ben Checker', role: 'checker', enabled: true, email_verified: false },
]

const TOKENS: ApiToken[] = [
  {
    id: 'token-1',
    name: 'ERP',
    scope: 'checker',
    client_id: 'bpc-token-1',
    created_by: 'anna@example.com',
    created_at: '2026-11-20T08:00:00Z',
    expires_at: '2027-11-20T08:00:00Z',
    last_used_at: NOW,
    revoked_at: null,
    status: 'active',
  },
]

const SECURITY_EVENTS: SecurityEventPage = {
  items: [
    {
      id: 'event-1',
      occurred_at: NOW,
      event_type: 'LOGIN',
      summary: 'Signed in with password and one-time code',
      actor_email: 'anna@example.com',
      subject_email: null,
      ip_address: '192.0.2.10',
      source: 'keycloak',
    },
  ],
  next_cursor: null,
  sync: { ok: true, message: null, imported: 0 },
}

/** Path after /api/v1 → answer. The first matching pattern wins. */
const ANSWERS: [RegExp, unknown][] = [
  [/^\/partners\/archived$/, []],
  [/^\/partners\/[^/]+\/checks$/, RESULTS],
  [/^\/partners\/[^/]+$/, PARTNER],
  [/^\/partners(\?.*)?$/, PARTNERS],
  [/^\/runs\/[^/]+\/notes$/, NOTES],
  [/^\/runs\/[^/]+$/, RUN],
  [/^\/history\/users$/, [{ id: USER_ID, name: 'Anna Admin' }]],
  [/^\/history(\?.*)?$/, HISTORY],
  [/^\/organization$/, ORGANIZATION],
  [/^\/trades$/, TRADES],
  [/^\/users$/, MEMBERS],
  [/^\/api-tokens$/, TOKENS],
  [/^\/security-events(\?.*)?$/, SECURITY_EVENTS],
]

const unmocked = new WeakMap<Page, string[]>()

/** API calls the page made that have no answer above; a test must end with none. */
export function unmockedCalls(page: Page): string[] {
  return unmocked.get(page) ?? []
}

/** Answers every API call from the data above; anything else is recorded and answered with 404. */
export async function mockApi(page: Page): Promise<void> {
  unmocked.set(page, [])
  await page.route('**/api/v1/**', async (route: Route) => {
    const url = new URL(route.request().url())
    const path = url.pathname.replace(/^\/api\/v1/, '') + url.search
    if (route.request().method() === 'POST' && path === '/checks') {
      // "Check" on the New check page: the partner is added and the run has already finished.
      const started: StartedCheck = {
        check_id: RUN_ID,
        partner_id: PARTNER_ID,
        status: 'complete',
        partner_created: true,
        run: RUN,
      }
      await route.fulfill({ status: 201, json: started })
      return
    }
    const answer = ANSWERS.find(([pattern]) => pattern.test(path))
    if (!answer) {
      unmocked.get(page)?.push(`${route.request().method()} ${path}`)
      await route.fulfill({ status: 404, json: { message: `No mock for ${path}` } })
      return
    }
    await route.fulfill({ json: answer[1] })
  })
  // No real Keycloak: the app must not try to renew the token in the background.
  await page.route(`${AUTHORITY}/**`, (route) => route.abort())
}
