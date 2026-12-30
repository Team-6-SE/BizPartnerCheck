# Security review (SCRUM-240, S10.3)

Review of BizPartnerCheck before release, December 2026, on `main` after PR #61. Guided by the
[OWASP Top 10](https://owasp.org/Top10/) and the [OWASP API Security Top 10](https://owasp.org/API-Security/).
What was checked, what was found, what was fixed, and what is accepted.

## Summary

| Area | Result |
|---|---|
| Dependencies (backend) | pip-audit: no known vulnerability |
| Dependencies (frontend) | npm audit: 1 critical in Vite (dev server) – **fixed** (8.3.5 → 8.4.4) |
| Secrets in repository and history | none found (only local development defaults and examples) |
| Demo accounts on servers | **fixed**: servers no longer import `admin@` / `demo@bizpartnercheck.local` |
| Access control and tenant isolation | 208 automatic tests over every API endpoint, no finding |
| Security headers | **fixed**: HSTS, CSP, X-Frame-Options, nosniff, Referrer- and Permissions-Policy |
| Container images | **fixed**: backend runs as non-root; CI builds and scans both images (Trivy) |
| Logging | **fixed**: requests refused with 401 are logged with a correlation ID |
| Refresh tokens | **hardened**: rotation on, a refresh token can be used once |

No critical or high finding is open.

## Findings and fixes

### 1. Demo accounts with public passwords on servers (high) – fixed

The realm file creates `demo@` and `admin@bizpartnercheck.local` for local development; their passwords are in the
README and `admin@` is a **platform admin**. On a server they had to be deleted by hand after the first start
(deployment.md); a forgotten step would leave a platform admin with a public password.

Fix: `compose.deploy.yml` runs `infra/keycloak/strip_demo_users.py` before Keycloak (service `keycloak_realm`).
Keycloak on a server imports only its output: the realm without people, with the service accounts the backend needs.
Local development keeps the demo users. Tests: `backend/tests/test_deploy_realm.py`.

**Existing staging server:** the realm was imported before this fix, so run the delete command in
[deployment.md](deployment.md#after-the-first-start) once and check in the Keycloak console (Users) that the two
users are gone.

### 2. Vite development server: remote code execution (critical, dev only) – fixed

`npm audit` reported GHSA-p4f5-76q4-ffq7 for Vite 8.3.0–8.3.6: a development server reachable from the network
(`--host`) lets others run code. Production is not affected (nginx serves the built files), developer machines are.
Fixed with `npm audit fix` (Vite 8.4.4); the CI job "Dependency audit" fails on such findings from now on.

### 3. No security headers (medium) – fixed

Caddy passed responses on without security headers. Now (`infra/Caddyfile`):

- every response: `Strict-Transport-Security` (1 year), `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (no camera, microphone, location, payment),
  no `Server` header;
- web app: `Content-Security-Policy` – scripts only from our own origin, connections only to our API and Keycloak,
  no framing (`frame-ancestors 'none'`), no plugins; plus `X-Frame-Options: DENY`;
- API: `X-Frame-Options: DENY` (no CSP: the API documentation loads Swagger UI from its CDN);
- Keycloak sets its own CSP and frame options.

The CSP was tested with the production build in Chrome on the landing, sign-in, registration and legal pages:
no violation. The build has no inline script and no `eval`. `style-src` allows inline styles (React style
attributes). After deploying, check the server once with `docker compose exec caddy caddy validate --config
/etc/caddy/Caddyfile` and open the app with the browser console open.

### 4. Backend container ran as root (medium) – fixed

The backend image now runs as user `app` (uid 10001). The first Trivy run found 7 critical vulnerabilities in
the Debian packages of the backend base image (gnutls CVE-2026-33845 and CVE-2026-42010, openssl CVE-2026-31789,
perl CVE-2026-13221, CVE-2026-42496 and CVE-2026-8376), all with fixes available: both Dockerfiles now install the
operating system security updates while building (`apt-get upgrade`, `apk upgrade`), and the uv download cache is
no longer left in the image. Our Python packages had no finding. A new CI job "Container images" builds both images on
every pull request, checks that the backend does not run as root and starts, and scans both images with Trivy
(fails on a critical vulnerability with a fix available; high ones are shown in the log). The frontend image keeps
nginx's own model (master as root, workers as `nginx`), see accepted risks.

### 5. Refused requests were not logged (low) – fixed

The request log (SCRUM-39) ran inside the token check, so requests refused with 401 were neither logged nor given
an `X-Correlation-ID` – exactly the attempts a log should show. The logging middleware now wraps everything.
Test: `test_refused_requests_are_logged_too`.

### 6. Refresh tokens could be reused (low) – hardened

Realm setting `revokeRefreshToken: true`, `refreshTokenMaxReuse: 0`: every refresh gives a new refresh token and the
old one stops working, so a stolen refresh token is useful at most once. Applies to new realm imports; on the
existing staging server set it in the Keycloak console: *Realm settings → Tokens → Revoke refresh token: On,
Refresh token max reuse: 0*.

## What was checked without finding

### Access control and tenant isolation (OWASP A01, API1, API3, API5)

`backend/tests/test_access_control.py` reads every endpoint from the OpenAPI document (49 endpoints), so new
endpoints are covered automatically:

- every endpoint except registration answers 401 without a token and with a token signed by another key;
- reviewers (users and API tokens) get 403 on every write;
- checkers get 403 on organisation-admin pages (users, API tokens, settings, export, deletion, security log);
- organisation admins get 403 on platform pages; API tokens never reach admin or platform pages;
- another organisation gets **404** on every endpoint with an id of ours (partners, runs, evidence, notes, PDF,
  Check API, API tokens) and finds none of our data in any list, export or log. A control test shows the same ids
  work for their own organisation, so the 404 comes from the organisation check;
- the same VAT number in another organisation creates its own partner, never ours.

Users of another organisation are covered by `test_users.py` (foreign users answer 404).

### Other points

| OWASP | Checked | Result |
|---|---|---|
| A02 Cryptographic failures | TLS 1.2/1.3 only (Caddy), HSTS, tokens RS256 from Keycloak, evidence SHA-256 | ok |
| A03 Injection | no SQL built from input (SQLAlchemy with parameters), no `eval`/`subprocess`/`pickle`, no `dangerouslySetInnerHTML` | ok |
| A04 Insecure design | rate limits: registration 5 per 15 min per IP, API tokens 60/min, Keycloak brute-force lockout after 5 failures | ok |
| A05 Misconfiguration | no CORS (same origin), unknown errors answer a generic 500 without details, docs public by design | ok |
| A07 Authentication | second factor required for org admins, password policy 12+ characters with history, access token 5 min, tokens in sessionStorage only | ok |
| A08 Integrity | evidence records hashed and append-only (database trigger), lock files with hashes | ok |
| A09 Logging | security log (Keycloak events, exports, decisions), JSON request log without tokens, IPs or query strings | ok after fix 5 |
| A10 SSRF | source URLs come only from server settings, never from requests | ok |
| Open redirect | sign-in return path checked by `safeReturnPath` | ok |
| Secrets | `.env` in `.gitignore` and `.dockerignore`; history scanned for keys (GitHub, AWS, private keys, API keys, SMTP passwords) | none |

## Accepted risks

- **Swagger UI from a CDN** on `/api/v1/docs`: the documentation is public by design (SCRUM-63); it has no CSP.
- **Local development defaults** (`LOCAL_DEV_SECRET`, demo passwords, `bizpartner` database password) are in the
  repository on purpose; `compose.deploy.yml` requires real values (`${VAR:?}`) for every secret.
- **Frontend nginx master runs as root** (standard nginx image); it only serves static files and has no secrets.
  Switching to `nginx-unprivileged` would change the port in Caddy and compose.
- **Registration rate limit per process** (in memory): with several API processes the limit is per process.
- **No external penetration test**: this review was done by the team; a professional test is recommended before
  a commercial launch.

- **Pillow CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9** (found 30 Dec 2026, no fixed version yet): `ImageMath` divide
  or modulo with `-1` on a crafted 32-bit TIFF crashes the process. BizPartnerCheck never calls `ImageMath` and
  never opens images from users; Pillow is only installed as a dependency of fpdf2 for the PDF report. The CI
  audit ignores exactly this advisory (`--ignore-vuln` in `.github/workflows/ci.yml`); remove the ignore and
  update Pillow as soon as a fixed version is released.

## How to repeat

```bash
cd backend && uv export --no-dev --no-hashes -o /tmp/req.txt && uvx pip-audit -r /tmp/req.txt
cd frontend && npm audit
cd backend && uv run pytest tests/test_access_control.py tests/test_deploy_realm.py
```

The CI jobs "Dependency audit" and "Container images" run the scans on every pull request.
