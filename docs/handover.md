# Handover to an operator (SCRUM-257, S10.4)

This document is for whoever runs BizPartnerCheck after the team: a customer's IT, a hosting partner or a
buyer of the product. It says where everything is, what it costs to run, which licences apply and what is
known not to be finished. State: Release 1.1, end of Sprint 5 (31 December 2026).

## 1. What you get

| Part | Where |
|---|---|
| Source code | GitHub `Team-6-SE/BizPartnerCheck`, branch `main` |
| Container images | GHCR `ghcr.io/team-6-se/bizpartnercheck-backend` and `-frontend`, tagged `staging` and with the commit SHA |
| Server files | `infra/`: `compose.deploy.yml`, `Caddyfile`, `deploy.env.example`, Keycloak realm and e-mail theme, scripts |
| Build and checks | GitHub Actions: `ci.yml` (tests, lint, dependency audit, image scan) and `deploy.yml` (deploy to staging) |
| Backlog and history | Jira project SCRUM (epics E1–E10) |
| Documentation | `docs/` (overview in section 6 below) |

The product is a modular monolith: one FastAPI backend (API and Celery worker), a React frontend, PostgreSQL,
Redis, Keycloak for sign-in and Caddy for TLS, all started with Docker Compose on one Linux VM
([architecture.md](architecture.md)).

## 2. Install, configure, run

Everything is in the [installation and operations guide](installation-guide.md). In short:

1. **Install** (section 2 of the guide): a Linux VM, Docker, two DNS names, copy `deploy.env.example` to
   `deploy.env`, fill in the secrets, `docker compose … up -d`. About an hour.
2. **Configure**: every setting is an environment variable in `deploy.env`; the example file explains each
   one. Important ones:
   - `DOMAIN`, `AUTH_DOMAIN`: the two host names.
   - `SMTP_*`, `SMTP_REPLY_TO`: the mail account for sign-in e-mails ([email-setup.md](email-setup.md)).
   - `FIRMENBUCH_API_KEY`, `GISA_API_KEY`: optional source keys; without them these sources are left out
     and every result says so.
   - `EVIDENCE_RETENTION_YEARS` (default 7), `API_TOKEN_RATE_LIMIT` (default 60 per minute),
     `FINANCIAL_EQUITY_RATIO_MIN_PERCENT` (8), `FINANCIAL_FILING_DEADLINE_MONTHS` (9).
   - `*_ADAPTER=fake-…` and `FINANCIALS_SOURCE=fake`: test sources, **never on a customer server**; the app
     logs a warning at start when one is on.
3. **Daily operations** (section 3): status, logs, restart, scaling the worker. The BMF list, the security log
   copy from Keycloak and the cleanup of interrupted checks run by themselves.
4. **Backups** (section 4): a daily `pg_dump` of both databases (app and Keycloak) with 14 days kept, a
   restore test that does not touch the running app, and the real restore. Copy the backup folder to a second
   place (another server or storage box); a backup on the same disk does not survive a lost server.
5. **Updates** (section 5): `git pull`, new images, `up -d`. Database migrations run when the backend starts.
   Every image is also tagged with its commit SHA, so a rollback is a tag change (a migration is not undone).
6. **Monitoring** ([monitoring.md](monitoring.md)): `/health` and `/ready`, structured JSON logs with a
   correlation id per request, the **Data source health** card for platform admins, and an alert e-mail when
   a source fails 3 times in a row or the BMF list is older than 24 hours.

**Yearly:** renew the personal GISA key (it expires after one year), do a restore test, check the
dependency audit in CI and update the images.

**Security:** see [security-review.md](security-review.md) for what was checked, what was fixed and the
accepted risks. Secrets live only in `deploy.env` on the server and in GitHub repository secrets, never in Git.
Demo users from the realm file are removed on servers by the `keycloak_realm` init service.

## 3. Running costs (estimate, December 2026)

For one server that serves several customer organizations (up to about 10,000 checks a day):

| Item | Cost | Note |
|---|---|---|
| VM, 2 vCPU, 4 GB RAM, 40 GB disk, EU | about €6–20 per month | e.g. Hetzner CX23 at about €5.50–6 per month excl. VAT after the June 2026 price change; small plans are sometimes sold out, then the next size up |
| Off-server backup storage | about €3–5 per month | e.g. a small storage box or object storage |
| Two DNS names | about €10–20 per year | or subdomains of a domain the operator has |
| SMTP for sign-in e-mails | €0 | a mailbox the operator already has; a transactional mail service has free plans for this volume |
| VIES, BMF list, HFU list, GISA, Firmenbuch (HVD) | €0 | public or free with a key; Firmenbuch needs an approved application at JustizOnline |
| Software licences | €0 | all open source, see section 4 |
| **Total** | **about €10–30 per month** | plus the operator's working time: about 1–2 hours a month for updates and checks |

Prices change: check the provider's current price before ordering. Not included: a professional penetration
test before a commercial launch (see section 5) and support for customers.

## 4. Licences

BizPartnerCheck uses only open-source software. No component needs a paid licence, and none forces the
product's own code to be published when it is run as a service. The full lists with versions are generated
from the lock files: [licences-backend.md](licences-backend.md) and [licences-frontend.md](licences-frontend.md).

**Backend (Python, 42 packages):** MIT 21, BSD 12, Apache-2.0 3 (plus 2 dual Apache/BSD), PSF-2.0 1, MIT-0 1,
and **LGPL-3.0** 2 (`psycopg`, `psycopg-binary`). LGPL is fine here: we use psycopg as an unchanged library. If
someone ships a changed psycopg, its changes must be published.

**Frontend (npm, 60 packages in the bundle and build):** MIT 48, Apache-2.0 3, ISC 3, BSD-3-Clause 1,
OFL-1.1 1 (the Geist font, may be bundled and used freely), and **MPL-2.0** 4 (`lightningcss`, only used at build
time, not shipped to the browser). `frontend@0.0.0 UNLICENSED` is our own app.

**Server components (container images):**

| Component | Licence | Note |
|---|---|---|
| PostgreSQL 17 | PostgreSQL License (permissive) | |
| Keycloak 26 | Apache-2.0 | |
| Caddy 2 | Apache-2.0 | |
| Redis 7 (`redis:7-alpine`) | BSD-3-Clause up to 7.2; RSALv2/SSPLv1 from 7.4 | Using Redis as an internal queue is allowed under both. Offering Redis itself as a service to others is not. Alternative if a customer's lawyers object: Valkey (BSD), a drop-in replacement. |
| Python, nginx, Alpine and Debian base images | PSF, BSD-2-Clause, various open source | |

**Our own code:** the repository has no licence file yet, so all rights stay with the team. Before the code
is sold or given to anyone, the team must decide on a licence or a contract (section 5).

**Data:** answers of the official sources are public sector information. The BMF and HFU lists are public; the
Firmenbuch HVD data is used under the conditions of the IWG application; GISA data under its terms of use.
The PDF reports and results say where the data came from and when.

## 5. Known limitations

| # | Limitation | Effect | What to do |
|---|---|---|---|
| 1 | **No real financial statement source.** Only the fake source with four sample companies exists (`FINANCIALS_SOURCE=fake`). | On a customer server the financial risk indicator is off (empty setting). | Connect a provider (e.g. a credit agency or the Firmenbuch documents) by implementing `FinancialStatementSource` ([financial-risk.md](financial-risk.md)). |
| 2 | **Firmenbuch name search not tested with the real key.** Request and answer follow the interface description. | The search on **New Check** may need small fixes with real data; checks by FN work. | Run the four tests in [register-search.md](register-search.md) ("To verify with the real key") once the key is approved. |
| 3 | **Restricted licences are a heuristic.** GISA texts like "eingeschränkt auf …" are found by words, the trade keys are not used yet. | A restricted licence shows **Unknown**, never **Held**. | Match on the GISA trade keys once the official code table is in ([required-licences.md](required-licences.md)). |
| 4 | **Registration rate limit per process** (in memory). | With several API processes the limit is per process. | Move the counter to Redis before scaling the API to more than one process. |
| 5 | **No external penetration test.** The security review was done by the team. | Unknown issues may remain. | Order a professional test before a commercial launch. |
| 6 | **No mail domain of our own.** The team decided to keep its existing mailbox for sign-in e-mails. | E-mails come from that mailbox; deliverability and branding depend on it. | A buyer sets up `no-reply@<their domain>` as in [email-setup.md](email-setup.md); only `deploy.env` changes. |
| 7 | **Swagger UI loads from a CDN** on `/api/v1/docs` and has no CSP. | The API docs need the CDN to be reachable. | Serve the Swagger files from the backend if this is a problem. |
| 8 | **Usability test with real users** (construction companies) has not been done. | Texts and flows were checked by the team and with automated accessibility tests only. | Run a test with 3–5 users from the target group. |
| 9 | **Frontend nginx master process runs as root** (standard image; it only serves static files). | Small risk only. | Switch to `nginx-unprivileged` and change the port in Caddy and compose. |
| 10 | **Screenshots in the user guide** show Release 1.0 in English. | New pages are described in words. | Take new screenshots in both languages. |
| 11 | **No licence for our own code** (section 4). | Nobody else may legally use or change it yet. | Team decision before handing over. |

## 6. Where to read more

| Topic | Document |
|---|---|
| How the app is used | [user-guide/en.md](user-guide/en.md), [user-guide/de.md](user-guide/de.md) |
| Install and operate | [installation-guide.md](installation-guide.md), [deployment.md](deployment.md), [monitoring.md](monitoring.md) |
| Security | [security-review.md](security-review.md), [authentication.md](authentication.md), [security-log.md](security-log.md) |
| Data and retention | [data-retention.md](data-retention.md), [evidence-records.md](evidence-records.md), [legal-texts.md](legal-texts.md) |
| Sources | [data-sources.md](data-sources.md) and one file per source (vies, bmf, hfu, firmenbuch, gisa) |
| API for ERP software | [check-api.md](check-api.md), [api-tokens.md](api-tokens.md), [developer-guide.md](developer-guide.md) |
| Architecture and code | [architecture.md](architecture.md), [tech-stack.md](tech-stack.md), [developer-guide.md](developer-guide.md) |
| Tests | [test-plan.md](test-plan.md), [test-report.md](test-report.md) |
| Demo and sales | [demo-script.md](demo-script.md), [product-overview.md](product-overview.md), [pricing.md](pricing.md) |
