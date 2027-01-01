# Test plan, Release 1.1 (SCRUM-246, S10.2)

The whole product is tested end to end once before the release: every feature from E1 to E9, with every role,
in both languages and on desktop and phone. Automated tests run on every pull request; this plan adds the
manual run on staging that only people can do. Results go into [test-report.md](test-report.md).

## 1. Scope

| In scope | Not in scope |
|---|---|
| All features of epics E1–E9 on staging | Load tests beyond the existing performance tests |
| Roles: Reviewer, Checker, Organization admin, Platform admin, API token | Real Firmenbuch and GISA keys (not available to the team; fake sources are used) |
| Languages: English and German | External penetration test (see [security-review.md](security-review.md)) |
| Desktop: Chrome, Firefox, Edge (latest); phone: Safari on iOS, Chrome on Android | Browsers older than two years |

## 2. Test levels

| Level | What | How | When |
|---|---|---|---|
| Unit and API | Rules, adapters, every endpoint, access control for all 49 endpoints and roles, tenant isolation | `cd backend && uv run pytest` (pytest, real PostgreSQL) | Every pull request (CI) |
| Frontend unit | Components, pages, texts in both languages | `cd frontend && npm test` and `npm run check:i18n` (vitest) | Every pull request (CI) |
| Accessibility | WCAG 2.1 AA checks on every page | `npm run test:a11y` (Playwright + axe) | Every pull request (CI) |
| Security scans | Dependency audit (pip-audit, npm audit), container image scan (Trivy) | CI jobs "Dependency audit" and "Container images" | Every pull request (CI) |
| End to end, manual | The cases in section 4 on staging | Two testers, the checklist below | Once before the release, and after every bug fix of severity High or Critical |

## 3. Setup for the manual run

1. Staging with the fake sources and sample statements as in [demo-script.md](demo-script.md), section 1.1.
2. Two organizations, **Org A** and **Org B**, each with an Organization admin, a Checker and a Reviewer.
   **Org A** has an **Own VAT Number**; **Org B** has none.
3. One user with the `platform-admin` role.
4. Demo data in Org A with `backend/examples/seed_demo.py`.
5. Mailpit or the team mailbox to read the sign-in e-mails.

**Severity of a bug:** Critical (data of another organization visible, data lost, no sign-in possible),
High (a main flow does not work), Medium (works with a workaround), Low (text, layout). Each bug is a Jira
issue under SCRUM-248 with steps, expected and actual result, browser, language and a screenshot.

## 4. Test cases

Each case is run in the language and on the device given in the last column; L = both languages,
P = also on a phone. "Pass" means the expected result is shown exactly.

### E1 Sign-in, registration and users

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-01 | none | **Register your company**, fill in the form, open the e-mail link, set a password | Organization created, user is Organization admin, e-mail in the chosen language | L, P |
| TC-02 | Org admin | First sign-in: set up the authenticator app, sign out, sign in with the code | 2FA required for every admin sign-in | L |
| TC-03 | any | 5 wrong passwords | Account locked for some minutes; the 6th try with the right password fails | EN |
| TC-04 | any | **Forgot Password?** | Reset e-mail arrives, new password works, old does not | DE |
| TC-05 | any | Stay idle 30 minutes | Signed out automatically | EN |
| TC-06 | Org admin | **Users**: invite a Checker, resend, change role, deactivate, remove | Each change works; the last active admin cannot be removed or downgraded | L |
| TC-07 | Checker, Reviewer | Open `/settings/users` and `/settings/security-log` directly by URL | Not shown; the API answers 403 | EN |

### E2–E4 Partners and checks

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-10 | Checker | **Partners → Add Partner** with a VAT number, then the same number again | Saved once; the second time a hint that it exists | L, P |
| TC-11 | Checker | Wrong formats: `ATU1234567`, `DE12345678A`, FN `12345` | Clear error at the field, nothing saved | L |
| TC-12 | Checker | **Check** a partner | All five cards fill in within seconds; overall Green/Yellow/Red with a summary | L, P |
| TC-13 | Checker | Org B (no own VAT number): check an Austrian partner | HFU card explains the missing own VAT number; result Yellow | EN |
| TC-14 | Checker | Set a source to `fake-timeout` on staging, check | That card shows **Error**, result Yellow and "incomplete", never Green | EN |
| TC-15 | Checker | Set BMF to `fake-finding`, check | Red, the BMF card names the entry | DE |
| TC-16 | Checker | **Edit**, **Archive**, **Archived Partners**, **Restore** | Old checks unchanged; archived partners cannot be checked | L |
| TC-17 | Reviewer | Try to add, edit or check a partner | Buttons hidden; read-only text shown; API answers 403 | L |

### E5 New Check, register search, EU partners

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-20 | Checker | **New Check**: search "Muster Bau", **Use this company**, **Run check** | Several matches; deleted companies cannot be chosen; the check runs with the chosen FN | L, P |
| TC-21 | Checker | **New Check** with a number the organization already has | No duplicate partner; the check belongs to the existing one | EN |
| TC-22 | Checker | Check `DE123456789` | VIES and BMF asked; HFU, Firmenbuch, GISA **Not applicable**; country shown on the partner page | L |

### E6 Results, evidence, history, notes

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-30 | Checker | Open a result, **Download PDF** in German and in English | PDF in the chosen language with hash, sources, times; download noted in the security log | L |
| TC-31 | any | Call `GET /api/v1/runs/{id}/evidence/verify` | Hash matches | EN |
| TC-32 | Checker | **History**: filter by name, number, dates, result, checked by; page 2 | Correct rows, newest first, 20 per page | L, P |
| TC-33 | Checker | **Notes and decisions**: add a note with **On hold**, then one with **Approved** | Both shown with author and time, cannot be edited; in the PDF; decision in the security log | L |
| TC-34 | Reviewer | Open a result with notes | Notes readable, no form | DE |

### E7 API and API tokens

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-40 | Org admin | **API Tokens → Create token** (checker scope, 7 days) | Secret shown once; token listed as **Active**; event in the security log | L |
| TC-41 | API token | `python backend/examples/check_client.py --vat ATU12345678 --pdf r.pdf` | Check finishes, PDF saved | – |
| TC-42 | API token | Same `--idempotency-key` twice | Same check id | – |
| TC-43 | API token (read only) | Start a check | 403 | – |
| TC-44 | API token | More than 60 requests in a minute | 429 with `Retry-After` | – |
| TC-45 | Org admin | **Revoke**, then use the token | 401 at once; status **Revoked** | EN |

### E8 Risk hints

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-50 | Checker | Check with **Baumeister** and **Dachdecker** (seed partner Fassadenbau Huber) | Baumeister **Held**, Dachdecker **Missing** (red box), traffic light unchanged | L |
| TC-51 | Checker | Open the four seeded Austrian partners | Financial indicator: no signs / negative equity / low ratio and late / overdue | L |
| TC-52 | Checker | A partner whose Firmenbuch person has the same name as a person on the BMF list. The fake Firmenbuch always names "Maria Muster", so this needs a matching BMF entry; otherwise mark it "automated only" (`tests/test_person_warning.py`) | **Possible match — please review**, traffic light unchanged | EN |

### E9 Organization, data, platform, legal

| ID | Role | Steps | Expected | Run in |
|---|---|---|---|---|
| TC-60 | any | **Settings → Language** EN ↔ DE, reload | Whole app switches, choice kept in the browser; no English text left on German pages | L, P |
| TC-61 | Org admin | **Export all checks** (DE reports) | ZIP with JSON, CSV and one PDF per check; event in the security log | L |
| TC-62 | Org admin | **Delete organization** in Org B: wrong name, then right name | Wrong name refused; right name deletes everything; users can no longer sign in | EN |
| TC-63 | Org admin, Org A | Try to open a partner or run of Org B by URL and by API | 404, nothing shown | EN |
| TC-64 | Platform admin | **Organizations**: suspend, check (refused), reactivate; **Data source health** card | As described in [platform-administration.md](platform-administration.md) | EN |
| TC-65 | none | Landing page, imprint, privacy, terms in both languages | Texts complete, operator contact e-mail correct | L, P |
| TC-66 | any | Keyboard only: sign in, add partner, run check, download PDF | Everything reachable, focus visible | EN |
| TC-67 | any | Dark mode and 200 % zoom on the result page | Readable, nothing cut off | DE |

## 5. Exit criteria

The release can go out when:

- all automated tests pass on `main`;
- every manual case was run and passed, or has a bug in Jira;
- no Critical or High bug is open (Medium and Low may be moved to the backlog with a team decision);
- the test report is filled in and signed off by both testers.
