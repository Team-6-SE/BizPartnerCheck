# Release notes

All notable changes to BizPartnerCheck. Versions follow [Semantic Versioning](https://semver.org/):
**major** for changes that break the API or need manual migration steps, **minor** for new features,
**patch** for fixes.

## How we release

1. All Jira items of the release are merged into `main` and CI is green.
2. The version is set in `backend/pyproject.toml`, `backend/app/main.py` (`FastAPI(version=…)`) and
   `frontend/package.json`, and a new section is added below (move the "Unreleased" items into it).
3. After that PR is merged, Ihor tags the merge commit on `main` and pushes the tag:
   ```bash
   git switch main && git pull
   git tag -a v1.0.0 -m "BizPartnerCheck 1.0.0"
   git push origin v1.0.0
   ```
4. On GitHub: **Releases → Draft a new release**, choose the tag, and paste the section below as description.

Customers install a tag, never a branch ([installation guide](docs/installation-guide.md)).

---

## [Unreleased]

### API for ERP software

- API documentation (SCRUM-63): the OpenAPI 3.1 document is published without sign-in at
  `/api/v1/openapi.json`, with the interactive documentation at `/api/v1/docs` (before:
  `/openapi.json` and `/docs`, which the staging proxy did not reach). Every endpoint has a
  description, request and answer examples and its error codes.
- [Developer guide](docs/developer-guide.md), [versioning policy](docs/api-versioning.md) and an
  [example client](backend/examples/check_client.py) in Python.

## [1.0.0] – Release 1.0

First release for customers. Date: the day the `v1.0.0` tag is set.

### Check business partners

- Partner directory: add partners by VAT number and/or Austrian company register number (FN), with format
  checks and no duplicates per organization; search, sort, edit (add a missing number), archive and restore
  (SCRUM-29, SCRUM-30, SCRUM-58, SCRUM-155).
- One **Check** asks all sources in parallel, through a Redis queue and a worker on the server, with time limits
  and retries per source (SCRUM-45, SCRUM-61):
  - **VIES**: VAT number valid, registered name and address, consultation number when the organization's own
    VAT number is set (SCRUM-31, SCRUM-40).
  - **BMF list of fake companies**: imported every 6 hours, match by VAT number, FN or name, warning when the
    list is older than 24 hours (SCRUM-35).
  - **ÖGK HFU list** (contractor liability), live query (SCRUM-36).
  - **Firmenbuch** (registration, insolvency, liquidation, managing directors) and **GISA** (business
    licences), when the API keys are set (SCRUM-43, SCRUM-44).
- **Overall result** Green / Yellow / Red with a plain explanation per source and a disclaimer on every result
  (SCRUM-46).
- **Evidence records**: every finished check run is sealed with a SHA-256 hash over its full content and
  cannot be changed or deleted afterwards; the API can verify a record (SCRUM-38).
- **Check history**: all check runs of the organization with filters (partner, number, dates, result, who
  checked) and a read-only view of each stored run (SCRUM-47).
- **PDF proof report** of every finished check in German or English, made from the evidence record and showing
  its hash; every download is logged (SCRUM-53).

### Organizations, users and security

- Self-registration of new organizations with e-mail confirmation (SCRUM-48).
- Sign-in, sign-out, password reset, lockout after failed attempts and automatic sign-out after 30 minutes,
  through Keycloak (SCRUM-27).
- Strict separation of organizations: every request only sees the data of the user's organization (SCRUM-28).
- Users and roles: organization admins invite users and give the roles Org Admin, Checker or Reviewer
  (SCRUM-49).
- Organization admins must use an authenticator app; security log with filters and CSV export (SCRUM-51).
- Platform administration: suspend, reactivate and delete customer organizations (SCRUM-50).

### App

- Landing page, light and dark theme, page transitions and four video guides for new users (SCRUM-56).
- Page description for search engines (SCRUM-228).

### Operations and documentation

- Docker Compose setup for one server with Caddy (HTTPS), daily database backups and a restore test (SCRUM-37).
- CI on every pull request: Ruff, pytest with ≥ 70 % coverage, oxlint, Vitest, type check, build and
  dependency audit (SCRUM-24, SCRUM-81).
- Installation and operations guide, user guide in German and English, architecture overview and these release
  notes (SCRUM-62).

### Not in this release

The New Check form and API tokens for ERP software show "Coming soon" in the app and come in a later release.

### Known limitations

- The app's own screens are in English; registration and sign-in pages are in German and English.
- Changes to the Keycloak realm file are only applied to new installations.
