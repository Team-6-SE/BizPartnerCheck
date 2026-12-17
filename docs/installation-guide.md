# Installation and operations guide (Release 1.0)

SCRUM-62 / T1.5.2. This guide is for the person who installs and runs BizPartnerCheck on their own server.
You don't need to know the code. You need a Linux server, two domain names and about an hour.

- How the parts fit together: [architecture.md](architecture.md)
- How the app is used: [user guide (English)](user-guide/en.md) · [Benutzerhandbuch (Deutsch)](user-guide/de.md)
- How the team's own test server is set up: [deployment.md](deployment.md)

---

## 1. What you need

| What | Details |
|---|---|
| Server | One Linux VM (Ubuntu 24.04 LTS or Debian 12 tested). Recommended: 2 vCPU, 4 GB RAM, 40 GB disk. |
| Software | Docker Engine 27 or newer with the Compose plugin (`docker compose version` works), and `git`. |
| Two domain names | One for the app (e.g. `check.example.com`) and one for sign-in (e.g. `auth.example.com`). Both DNS `A` records point to the server's IP address. |
| Open ports | 80 and 443 from the internet (Caddy gets the TLS certificates from Let's Encrypt over port 80). Nothing else needs to be open. |
| Outgoing internet | To the EU VIES service, the BMF and ÖGK websites, JustizOnline (Firmenbuch) and gisa.gv.at. |
| Mail server | SMTP account for sign-in e-mails (registration link, invitations, password reset). |
| Optional keys | Firmenbuch API token from JustizOnline ([firmenbuch.md](firmenbuch.md)) and GISA API key from gisa.gv.at ([gisa.md](gisa.md)). Without them, checks leave these two sources out and say so. |

Install Docker on Ubuntu (official packages):

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"     # then sign out and in again
docker compose version              # must print v2.x
```

---

## 2. Install

### 2.1 Get the code

```bash
sudo mkdir -p /opt/bizpartnercheck-src /opt/bizpartnercheck
sudo chown "$USER" /opt/bizpartnercheck-src /opt/bizpartnercheck
git clone https://github.com/team-6-se/bizpartnercheck.git /opt/bizpartnercheck-src
cd /opt/bizpartnercheck-src
git checkout v1.0.0                 # the released version
cp -r infra/. /opt/bizpartnercheck/ # compose file, Caddyfile, Keycloak setup, backup scripts
```

`/opt/bizpartnercheck-src` holds the source code, `/opt/bizpartnercheck` is where the app runs.

### 2.2 Settings

```bash
cd /opt/bizpartnercheck
cp deploy.env.example deploy.env
chmod 600 deploy.env
nano deploy.env
```

Fill in every `REPLACE_WITH_…` and `example.com` value:

| Setting | What to enter |
|---|---|
| `DOMAIN` | Your app domain, e.g. `check.example.com` |
| `AUTH_DOMAIN` | Your sign-in domain, e.g. `auth.example.com` |
| `POSTGRES_PASSWORD` | A long random password. Use the **same** password inside `DATABASE_URL`. |
| `OIDC_ISSUER`, `OIDC_JWKS_URL` | Replace `auth.example.com` with your `AUTH_DOMAIN` |
| `KEYCLOAK_DB_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD` | Long random passwords. The admin password opens the Keycloak console. |
| `KEYCLOAK_API_CLIENT_SECRET`, `KEYCLOAK_REGISTRATION_CLIENT_SECRET` | Two different random values |
| `SMTP_*` | Your mail server: a business sender on your own domain with SPF, DKIM and DMARC ([email-setup.md](email-setup.md)) |
| `FIRMENBUCH_API_KEY`, `GISA_API_KEY` | Optional, see section 1 |

Make random values with `openssl rand -hex 32`. Leave all `*_ADAPTER` settings **empty** on a real
installation: anything else gives fake answers that are meant for tests only.

`deploy.env` contains all secrets. Never copy it into Git, e-mail or chat.

### 2.3 Build the app images

The frontend contains the sign-in address, so the images are built on your server for your domain:

```bash
cd /opt/bizpartnercheck-src
AUTH_DOMAIN=$(grep '^AUTH_DOMAIN=' /opt/bizpartnercheck/deploy.env | cut -d= -f2)
docker build -t ghcr.io/team-6-se/bizpartnercheck-backend:staging backend
docker build -t ghcr.io/team-6-se/bizpartnercheck-frontend:staging \
  --build-arg VITE_OIDC_AUTHORITY="https://$AUTH_DOMAIN/realms/bizpartnercheck" frontend
```

The image names must stay exactly like this, because `compose.deploy.yml` uses them. Building takes a few
minutes.

### 2.4 Start

```bash
cd /opt/bizpartnercheck
docker compose --env-file deploy.env -f compose.deploy.yml up -d
docker compose --env-file deploy.env -f compose.deploy.yml ps
```

All services should show `running` (the databases `healthy`) after about a minute. Keycloak needs up to 60
seconds on its first start. The backend creates all database tables by itself.

Do **not** run `docker compose … pull`: it would replace your own images with the team's test images.

### 2.5 Demo accounts

The local sign-in setup has two demo accounts whose passwords are public. A server installed with this version never
gets them: the `keycloak_realm` service removes them before Keycloak imports the realm. Check in the Keycloak console
(*Users*) that the list is empty. Only if you installed an older version, delete them once:

```bash
cd /opt/bizpartnercheck
docker compose --env-file deploy.env -f compose.deploy.yml exec keycloak sh -c '
  /opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080 --realm master \
    --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" &&
  for u in demo@bizpartnercheck.local admin@bizpartnercheck.local; do
    id=$(/opt/keycloak/bin/kcadm.sh get users -r bizpartnercheck -q username=$u --fields id --format csv --noquotes)
    [ -n "$id" ] && /opt/keycloak/bin/kcadm.sh delete users/$id -r bizpartnercheck
  done'
```

### 2.6 Check that it works

1. Open `https://<DOMAIN>` in a browser: the landing page loads with a valid certificate. On the server,
   `dc exec backend …/health` (section 3) answers `{"status":"ok"}`.
2. Choose **Register your company** and register with your own e-mail address. Open the link in the e-mail
   and set a password. You are the organization admin and set up an authenticator app at the first sign-in.
3. In **Partners**, add a partner with a real Austrian VAT number and press **Check**. After a few seconds
   every source shows a result and the overall result (green, yellow or red) appears.
4. In **Settings**, enter your own VAT number (VIES then returns a consultation number as proof).

If a step fails, see section 6.

### 2.7 Turn on daily backups

```bash
sudo crontab -l 2>/dev/null | cat - /opt/bizpartnercheck/scripts/backup.cron | sudo crontab -
sudo bash /opt/bizpartnercheck/scripts/backup.sh        # first backup now
```

Backups go to `/var/backups/bizpartnercheck` every night at 02:00 and are kept for 14 days. Copy this folder to
a second place (another server or storage) regularly: a backup on the same disk does not help when the disk fails.

---

## 3. Daily operations

All commands run in `/opt/bizpartnercheck`. To keep them short, set once per terminal:

```bash
cd /opt/bizpartnercheck
alias dc='docker compose --env-file deploy.env -f compose.deploy.yml'
```

| Task | Command |
|---|---|
| Status of all services | `dc ps` |
| Logs of one service (last hour, follow) | `dc logs --since 1h -f backend` (or `worker`, `keycloak`, `caddy`) |
| Restart one service | `dc restart backend` |
| Stop everything (data stays) | `dc down` |
| Start everything | `dc up -d` |
| More check capacity | `dc up -d --scale worker=2` |
| Is the API alive? | `dc exec backend python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/health').read())"` → `b'{"status":"ok"}'` |

What runs by itself:

- **BMF list of fake companies**: imported a few seconds after the backend starts, then every 6 hours. If the
  list is older than 24 hours, results say so ([bmf.md](bmf.md)).
- **Security log**: sign-in events are copied from Keycloak every 5 minutes ([security-log.md](security-log.md)).
- **Interrupted checks**: a check that is still running after 2 minutes (e.g. after a restart) is closed as
  incomplete, so it never looks like a clean result.
- **Certificates**: Caddy renews them before they expire.

### Users and sign-in

Organization admins manage their users in the app (**Users**). The Keycloak console
(`https://<AUTH_DOMAIN>/admin`, user `admin` and `KEYCLOAK_ADMIN_PASSWORD`) is only needed for:

- an admin who lost the phone with the authenticator app: **Users** → the user → **Credentials** → delete
  **OTP**. At the next sign-in they set up a new one.
- a user who is locked after 5 wrong passwords: wait 5 minutes (up to 15 after repeated attempts), or
  **Users** → the user → switch off **Temporarily locked**.
- giving someone the `platform-admin` role: **Users** → the user → **Role mapping**.

### Platform administration

A user with the `platform-admin` role sees **Organizations** in the app: every customer organization with its
number of users and checks. **Suspend** stops an organization from starting new checks (its users can still sign in
and read their data); **Reactivate** undoes it. **Delete** removes an organization with all its partners and
checks for good; it only works when the organization is suspended, has no users left and its name is typed in.
Every one of these actions is written to the security log. Details: [platform-administration.md](platform-administration.md).

![Organizations page for platform administrators](user-guide/images/platform-organizations.png)

### Yearly tasks

- The **GISA API key** is personal and expires after one year. Request a new one at gisa.gv.at, put it in
  `deploy.env` and run `dc up -d`.
- Do a **restore test** (section 4.2) at least once a year and after every update with database changes.

---

## 4. Backup and restore

### 4.1 What is backed up

| File | Contents |
|---|---|
| `bizpartnercheck_<time>.dump` | Organizations, partners, all check runs and results, evidence records, security log, BMF list |
| `keycloak_<time>.dump` | Users, password hashes, authenticator apps, roles |

Both are needed for a full restore. `deploy.env` is not in the backup: keep a copy in your password manager.

### 4.2 Restore test (safe, no effect on the running app)

```bash
cd /opt/bizpartnercheck
bash scripts/restore-test.sh "$(ls -t /var/backups/bizpartnercheck/bizpartnercheck_*.dump | head -1)"
```

It restores the dump into a temporary database and prints the number of tables. More than 0 means the backup is usable.

### 4.3 Real restore (replaces the current data)

```bash
cd /opt/bizpartnercheck
dc stop backend worker
dc exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < /var/backups/bizpartnercheck/bizpartnercheck_<time>.dump
dc start backend worker

dc stop keycloak
dc exec -T keycloak_db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < /var/backups/bizpartnercheck/keycloak_<time>.dump
dc start keycloak
```

Use dumps with the same `<time>` for both databases.

### 4.4 Moving to a new server

Install the new server as in section 2 with the **same** `deploy.env`, but stop after 2.4 (skip 2.5). Copy the
newest two dumps over, restore them as in 4.3, then point the DNS records to the new server.

---

## 5. Updates

Make a backup first (`sudo bash scripts/backup.sh`), then:

```bash
cd /opt/bizpartnercheck-src
git fetch --tags
git checkout v1.0.1                  # the new version, see CHANGELOG.md
cp -r infra/. /opt/bizpartnercheck/  # does not touch deploy.env
# then build the images again as in 2.3, and:
cd /opt/bizpartnercheck && dc up -d
```

Read the release notes in `CHANGELOG.md` first: a new version can need new settings in `deploy.env` (they are
listed under "Upgrade notes"). Database changes are applied automatically when the backend starts.

**Going back**: check out the previous tag, build again and run `dc up -d`. Database changes are not undone by
this; if the new version changed the database, restore the backup from before the update (4.3).

Changes to the Keycloak realm file (`keycloak/import/…`) are **not** applied to an existing installation.
The release notes say when such a change has to be made by hand in the Keycloak console.

---

## 6. Problems and solutions

| What you see | Cause and solution |
|---|---|
| Browser: certificate error or "connection refused" | DNS does not point to the server yet, or port 80/443 is blocked. Check `dc logs caddy`. |
| Sign-in page shows "Invalid redirect uri" | `DOMAIN` was different when Keycloak started for the first time. Fix it in the Keycloak console → Clients → `bizpartnercheck-web` → Valid redirect URIs (`https://<DOMAIN>/*`). |
| After sign-in: endless loop or "401" | The frontend image was built for another `AUTH_DOMAIN` (2.3), or `OIDC_ISSUER` does not match `https://<AUTH_DOMAIN>/realms/bizpartnercheck`. |
| No e-mails arrive | Check `SMTP_*`, run `sh scripts/apply-keycloak-email.sh` (Keycloak reads the realm file only once), then Keycloak console → Realm settings → Email → **Test connection**. Look at `dc logs keycloak`. See [email-setup.md](email-setup.md). |
| BMF shows "Error: not imported yet" | Wait a minute after a start. If it stays: `dc logs backend | grep -i bmf` (no internet access to the BMF?). |
| A source always shows "Error" | The server cannot reach that service, or the API key is wrong or expired. `dc logs worker` shows the reason. |
| Firmenbuch or GISA are "Not checked" | No API key in `deploy.env`. This is allowed; add the key and run `dc up -d`. |
| Checks stay "running" | The worker does not run: `dc ps worker`, `dc logs worker`. After 2 minutes such checks are closed as incomplete. |
| Security log is empty | `KEYCLOAK_API_CLIENT_SECRET` in `deploy.env` differs from the client secret in Keycloak (Clients → `bizpartnercheck-api` → Credentials). |
| Registration fails | Same as above for `KEYCLOAK_REGISTRATION_CLIENT_SECRET` and the client `bizpartnercheck-registration`. |
| Disk full | `docker system prune` removes old images. Old backups are removed after 14 days. |

When you ask for help, send the output of `dc ps` and `dc logs --since 1h <service>`, never `deploy.env`.

---

## 7. API for other software

The web app uses a REST API under `https://<DOMAIN>/api/v1`. Every call needs a sign-in token
([authentication.md](authentication.md)). API tokens for ERP or accounting software and the published API
reference come with S7 (the **API Tokens** page shows "Coming soon" in Release 1.0). Until then the
backend's interactive reference (`/docs`) cannot be reached from outside the server.
