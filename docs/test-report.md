# Test report, Release 1.1 (SCRUM-249, S10.2)

Results of the test plan [test-plan.md](test-plan.md). Part 1 (automated) is filled in. Part 2 (end-to-end run) is
filled in except for the points that need a person; the release is **not** signed off until a person has finished the open points.

## Part 1: automated tests

Code: `main` at `4e0784c` plus the branch `SCRUM-248-e2e-bugs` with the fixes of part 3.
Run on 1 January 2027 on Linux, Python 3.13, PostgreSQL 16, Node 22.

| Suite | Command | Result |
|---|---|---|
| Backend: unit, API, adapters, rules | `cd backend && uv run pytest` | **1365 passed**, 2 skipped, 0 failed (60 s) |
| … of these: access control and tenant isolation, all 49 endpoints × roles | `uv run pytest tests/test_access_control.py` | **208 passed** |
| … of these: demo seed script (new) | `uv run pytest tests/test_seed_demo.py` | **5 passed** |
| Backend lint and format | `uv run ruff check . && uv run ruff format --check .` | passed |
| Frontend unit | `cd frontend && npm test` | **71 passed** in 18 files |
| Frontend texts EN/DE complete | `npm run check:i18n` | **4 passed** |
| Accessibility (WCAG 2.1 AA, axe) | `npm run test:a11y` | **128 passed**, 18 skipped by design: Chromium on desktop, phone (412 and 320 px), fold and tablet sizes. Firefox and WebKit run in CI |
| Dependency audit | CI "Dependency audit" (pip-audit, npm audit) | passed on PR #62 |
| Container image scan | CI "Container images" (Trivy, HIGH/CRITICAL) | passed on PR #62, after the OS package updates in [security-review.md](security-review.md) |

**Performance:** the 2 skipped tests are the performance tests. They only run on request and were run on the same day;
both passed. 20 checks started at once: 95 % finished within 10.5 s (limit 15 s). The first run failed in the
clean-up after the measurement, because that part of the test was older than the evidence records; fixed in the test.

```bash
cd backend && RUN_PERFORMANCE_TESTS=1 uv run pytest tests/test_check_run_performance.py tests/test_history_performance.py
```

**Coverage of the plan by automated tests:** every case in sections E1–E9 of the plan has API tests behind it,
except the parts only a person can judge: e-mails arriving, the authenticator app, layout on a phone, wording,
dark mode and zoom. Those are the focus of part 2.

## Part 2: end-to-end run (SCRUM-247)

**Run by:** Claude (AI assistant), started by Ihor Kozak, on 1 January 2027, commit `4e0784c` and then the fixes of
part 3. **Where:** Ihor's computer (`localhost`, Chrome 159 on Windows), with Keycloak, PostgreSQL and Mailpit in
Docker and the fake sources. No staging server was available, so nothing was tested on staging.

- **Pass**: done in the browser. **Pass (API)**: the real server was asked from the signed-in page, the buttons
  themselves were not clicked. **Automated**: covered by automated tests only.
- **Layout**: page checked at phone width on a computer. No real phone was used.
- **Not run**: still open for a person.

| ID | EN desktop | DE desktop | Phone | Bug / note |
|---|---|---|---|---|
| TC-01 Register | Pass | Pass | Layout | SCRUM-262 (text of the e-mail), fixed and retested |
| TC-02 2FA for admins | Pass | Pass | – | |
| TC-03 Lockout | Pass | – | – | After 5 wrong passwords the right one is refused too |
| TC-04 Password reset | Pass | Not run | – | Run in English. Old password no longer works. A second tab left open on the sign-in page shows "Sign-In Problem"; "Try Again" solves it |
| TC-05 Idle sign-out | Pass | – | – | Clock of the page moved: still signed in after 29 minutes, signed out after 31 |
| TC-06 Manage users | Pass (API) | Page opened | – | Invite, resend, role, deactivate, remove; the last admin is protected. SCRUM-260, fixed and retested |
| TC-07 Admin pages for others | Pass (API) | – | – | 403 for a reviewer on users, security log, tokens, export, platform |
| TC-10 Add partner | Not run | Pass | Layout | |
| TC-11 Wrong formats | Not run | Pass | – | Two wrong VAT numbers in the form; the FN format by automated tests |
| TC-12 Run a check | Pass (API) | Pass | Layout | |
| TC-13 No own VAT number | Automated | – | – | The test source `HFU_ADAPTER=fake-ok` answers without the number, so this needs the real source |
| TC-14 Source timeout | Automated | – | – | |
| TC-15 BMF finding | – | Automated | – | |
| TC-16 Edit, archive, restore | Pass (API) | Not run | – | Archived partners are not checked (409), history stays |
| TC-17 Reviewer read-only | Pass after fix | Not run | – | SCRUM-261: buttons were shown, the API refused all 15 actions tried |
| TC-20 New Check with name search | Not run | Pass | Layout | |
| TC-21 New Check, existing partner | Pass after fix | – | – | SCRUM-259 |
| TC-22 EU partner | Pass | Pass (API) | – | |
| TC-30 PDF report | Generated | Generated | – | Files are created in both languages; **a person must open and read them** |
| TC-31 Evidence verify | Pass | – | – | Also valid after notes were added |
| TC-32 History filters | Pass (API) | Page opened | Layout | 24 checks, two pages, no row twice |
| TC-33 Notes and decisions | Not run | Pass | – | HTML in a note is shown as text. Notes in the PDF: see TC-30 |
| TC-34 Reviewer reads notes | – | Pass (API) | – | Reading works, writing is refused (403) |
| TC-40 Create API token | Not run | Pass (API) | – | The secret is not in the list afterwards |
| TC-41 Example client | Automated | – | – | `tests/test_example_client.py` |
| TC-42 Idempotency | Automated | – | – | `tests/test_check_api.py` |
| TC-43 Read-only token | Pass | – | – | 403 |
| TC-44 Rate limit | Pass | – | – | 429 after 60 requests, with `Retry-After` |
| TC-45 Revoke | Pass | – | – | 401 at once |
| TC-50 Required licences | Not run | Pass | – | |
| TC-51 Financial indicator | Pass (API) | Not run | – | Risk for three of the seeded numbers, no signs for the fourth |
| TC-52 Person warning | Automated | – | – | `tests/test_person_warning.py` |
| TC-60 Language switch | Pass | Pass | Layout | |
| TC-61 Export | Not run | Pass (API) | – | ZIP created and logged; **a person must open it** |
| TC-62 Delete organization | Pass | – | – | Wrong name refused; afterwards the admin cannot sign in |
| TC-63 Other organization | Pass | – | – | 404 for run, evidence, PDF, notes, partner, edit and check |
| TC-64 Platform admin | Pass | – | – | Suspend, reactivate, source health. That a suspended organization cannot check: automated |
| TC-65 Landing and legal pages | Landing only | Pass | Layout | |
| TC-66 Keyboard only | Automated | – | – | `a11y/flows.spec.ts` |
| TC-67 Dark mode and zoom | – | Pass | – | Result page at half width (like 200 %) in dark mode |

**Still open for the team:** real phones (Safari on iOS, Chrome on Android), Firefox and Edge by hand, opening the PDF
reports and the export, the cases marked "Not run", and a short run on staging once a server exists.

Testers: ____________________ and ____________________ Date: ____________ Phones used: ____________________

## Part 3: bugs found (SCRUM-248)

| Jira | Case | Severity | Short description | Status |
|---|---|---|---|---|
| SCRUM-258 | – | High | Dashboard said "No checks yet, coming soon" although checks exist | Fixed, retested |
| SCRUM-259 | TC-21 | Medium | New Check ignored a number the saved partner does not have; the result could be green | Fixed, retested |
| SCRUM-260 | TC-06 | Medium | Security log did not name the admin who changed a user | Fixed, retested |
| SCRUM-261 | TC-17 | Medium | Reviewers and admins saw buttons and menu items they may not use | Fixed, retested |
| SCRUM-262 | TC-01 | Low | Misleading texts (registration e-mail, own VAT number, sign-in pages, test BMF source) | Fixed; German sign-in pages not looked at again |

## Part 4: result

- [ ] All automated tests pass on `main` after the last merge
- [ ] Every manual case passed or has a bug
- [ ] No Critical or High bug open
- [ ] Medium and Low bugs moved to the backlog by team decision

Signed off: ____________________ ____________________ Date: ____________
