# Test report, Release 1.1 (SCRUM-249, S10.2)

Results of the test plan [test-plan.md](test-plan.md). Part 1 (automated) is filled in. Part 2 (manual run on
staging) is filled in by the testers; until then the release is **not** signed off.

## Part 1: automated tests

Code: `main` at `901e009` plus the Sprint 5 branch for S10.4 (demo seed script and its tests).
Run on 30 December 2026 on Linux, Python 3.13, PostgreSQL 16, Node 22.

| Suite | Command | Result |
|---|---|---|
| Backend: unit, API, adapters, rules | `cd backend && uv run pytest` | **1362 passed**, 2 skipped, 0 failed (43 s) |
| … of these: access control and tenant isolation, all 49 endpoints × roles | `uv run pytest tests/test_access_control.py` | **208 passed** |
| … of these: demo seed script (new) | `uv run pytest tests/test_seed_demo.py` | **5 passed** |
| Backend lint and format | `uv run ruff check . && uv run ruff format --check .` | passed |
| Frontend unit | `cd frontend && npm test` | **70 passed** in 17 files |
| Frontend texts EN/DE complete | `npm run check:i18n` | **4 passed** |
| Accessibility (WCAG 2.1 AA, axe) | `npm run test:a11y` | **62 passed**, desktop Chrome (last CI run on PR #62; not repeated locally because the browser download is blocked here) |
| Dependency audit | CI "Dependency audit" (pip-audit, npm audit) | passed on PR #62 |
| Container image scan | CI "Container images" (Trivy, HIGH/CRITICAL) | passed on PR #62, after the OS package updates in [security-review.md](security-review.md) |

**Skipped:** the two performance tests (`test_check_run_performance.py`, `test_history_performance.py`) only
run with `RUN_PERFORMANCE_TESTS=1`, because they take minutes. They passed when their stories were done
(S3 and S5); run them again before the release with:

```bash
cd backend && RUN_PERFORMANCE_TESTS=1 uv run pytest tests/test_check_run_performance.py tests/test_history_performance.py
```

**Coverage of the plan by automated tests:** every case in sections E1–E9 of the plan has API tests behind it,
except the parts only a person can judge: e-mails arriving, the authenticator app, layout on a phone, wording,
dark mode and zoom. Those are the focus of part 2.

## Part 2: manual end-to-end run on staging (SCRUM-247)

Testers: ____________________ and ____________________ Date: ____________ Staging version (commit): ________

Fill in one line per case: **Pass**, **Fail** (with the Jira bug), or **Not run** (with the reason).

| ID | EN desktop | DE desktop | Phone | Bug / note |
|---|---|---|---|---|
| TC-01 Register | | | | |
| TC-02 2FA for admins | | | – | |
| TC-03 Lockout | | – | – | |
| TC-04 Password reset | – | | – | |
| TC-05 Idle sign-out | | – | – | |
| TC-06 Manage users | | | – | |
| TC-07 Admin pages for others | | – | – | |
| TC-10 Add partner | | | | |
| TC-11 Wrong formats | | | – | |
| TC-12 Run a check | | | | |
| TC-13 No own VAT number | | – | – | |
| TC-14 Source timeout | | – | – | |
| TC-15 BMF finding | – | | – | |
| TC-16 Edit, archive, restore | | | – | |
| TC-17 Reviewer read-only | | | – | |
| TC-20 New Check with name search | | | | |
| TC-21 New Check, existing partner | | – | – | |
| TC-22 EU partner | | | – | |
| TC-30 PDF report | | | – | |
| TC-31 Evidence verify | | – | – | |
| TC-32 History filters | | | | |
| TC-33 Notes and decisions | | | – | |
| TC-34 Reviewer reads notes | – | | – | |
| TC-40 Create API token | | | – | |
| TC-41 Example client | | – | – | |
| TC-42 Idempotency | | – | – | |
| TC-43 Read-only token | | – | – | |
| TC-44 Rate limit | | – | – | |
| TC-45 Revoke | | – | – | |
| TC-50 Required licences | | | – | |
| TC-51 Financial indicator | | | – | |
| TC-52 Person warning | | – | – | |
| TC-60 Language switch | | | | |
| TC-61 Export | | | – | |
| TC-62 Delete organization | | – | – | |
| TC-63 Other organization | | – | – | |
| TC-64 Platform admin | | – | – | |
| TC-65 Landing and legal pages | | | | |
| TC-66 Keyboard only | | – | – | |
| TC-67 Dark mode and zoom | – | | – | |

Browsers used: ______________________________ Phones used: ______________________________

## Part 3: bugs found (SCRUM-248)

| Jira | Case | Severity | Short description | Status |
|---|---|---|---|---|
| | | | | |

## Part 4: result

- [ ] All automated tests pass on `main` after the last merge
- [ ] Every manual case passed or has a bug
- [ ] No Critical or High bug open
- [ ] Medium and Low bugs moved to the backlog by team decision

Signed off: ____________________ ____________________ Date: ____________
