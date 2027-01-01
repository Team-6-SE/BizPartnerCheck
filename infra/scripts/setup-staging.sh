#!/usr/bin/env bash
# Sets up the staging (demo) server in one go (docs/deployment.md, "Staging in one go").
#
# On a fresh Ubuntu server with ports 80 and 443 open and both names pointing to it:
#
#   git clone https://github.com/Team-6-SE/bizpartnercheck.git
#   cd bizpartnercheck
#   bash infra/scripts/setup-staging.sh <app name> <sign-in name>
#   e.g. bash infra/scripts/setup-staging.sh bizpartner-demo.duckdns.org bizpartner-auth.duckdns.org
#
# It installs Docker, writes /opt/bizpartnercheck/deploy.env with random secrets and the
# fake sources, builds the images and starts everything. Running it again updates the
# server to the code in this folder; deploy.env and all data stay as they are.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/bizpartnercheck}"
SOURCE_DIR="$(cd "$(dirname "$0")/../.." && pwd)"

fail() { echo "ERROR: $*" >&2; exit 1; }
step() { printf '\n== %s\n' "$*"; }

[ $# -eq 2 ] || fail "Use: bash infra/scripts/setup-staging.sh <app name> <sign-in name>"
DOMAIN="$1"
AUTH_DOMAIN="$2"
for name in "$DOMAIN" "$AUTH_DOMAIN"; do
  [[ "$name" =~ ^[a-z0-9-]+(\.[a-z0-9-]+)+$ ]] || fail "'$name' is not a host name (no https://, no slash)."
done
[ "$DOMAIN" != "$AUTH_DOMAIN" ] || fail "The app and the sign-in need two different names."

step "Checking the names"
my_ip="$(curl -4 -fsS --max-time 10 https://api.ipify.org)" || fail "No internet connection."
for name in "$DOMAIN" "$AUTH_DOMAIN"; do
  name_ip="$(getent ahostsv4 "$name" | awk 'NR==1 {print $1}' || true)"
  [ "$name_ip" = "$my_ip" ] || fail "$name points to '${name_ip:-nothing}', but this server is $my_ip. Correct it at your DNS provider, wait a few minutes and try again."
  echo "$name -> $name_ip"
done

step "Docker"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
  sudo sh /tmp/get-docker.sh
fi
sudo docker compose version

step "Files in $APP_DIR"
sudo mkdir -p "$APP_DIR"
sudo chown "$(id -u):$(id -g)" "$APP_DIR"
cp -R "$SOURCE_DIR/infra/." "$APP_DIR/"
cd "$APP_DIR"

if [ -f deploy.env ]; then
  echo "deploy.env exists already, it stays as it is."
  if ! grep -qx "DOMAIN=$DOMAIN" deploy.env || ! grep -qx "AUTH_DOMAIN=$AUTH_DOMAIN" deploy.env; then
    fail "deploy.env belongs to other names. Use the names in $APP_DIR/deploy.env."
  fi
else
  step "Mail account for the sign-in e-mails (registration, invitations, password reset)"
  echo "The password is not shown while you type and is stored only in $APP_DIR/deploy.env."
  read -rp "SMTP server (e.g. smtp.gmail.com): " smtp_host
  read -rp "SMTP user (usually the e-mail address): " smtp_user
  read -rp "Sender address [$smtp_user]: " smtp_from
  read -rsp "SMTP password (for Gmail an app password): " smtp_password
  echo
  smtp_from="${smtp_from:-$smtp_user}"
  # Gmail shows app passwords in groups of four; the spaces are not part of it.
  [ "$smtp_host" != "smtp.gmail.com" ] || smtp_password="${smtp_password// /}"
  [ -n "$smtp_host" ] && [ -n "$smtp_user" ] && [ -n "$smtp_password" ] || fail "All mail settings are needed."
  case "$smtp_host$smtp_user$smtp_from$smtp_password" in
    *"'"*) fail "A ' in the mail settings is not supported. Use another password." ;;
  esac

  secret() { openssl rand -hex 32; }
  db_password="$(secret)"
  umask 077
  cat > deploy.env.new <<SETTINGS
DOMAIN=$DOMAIN
AUTH_DOMAIN=$AUTH_DOMAIN
POSTGRES_USER=bizpartner
POSTGRES_PASSWORD=$db_password
POSTGRES_DB=bizpartner
DATABASE_URL=postgresql+psycopg://bizpartner:$db_password@db:5432/bizpartner
OIDC_ISSUER=https://$AUTH_DOMAIN/realms/bizpartnercheck
OIDC_JWKS_URL=https://$AUTH_DOMAIN/realms/bizpartnercheck/protocol/openid-connect/certs
KEYCLOAK_DB_PASSWORD=$(secret)
KEYCLOAK_ADMIN_USER=admin
KEYCLOAK_ADMIN_PASSWORD=$(secret)
KEYCLOAK_API_CLIENT_SECRET=$(secret)
KEYCLOAK_REGISTRATION_CLIENT_SECRET=$(secret)
SMTP_HOST='$smtp_host'
SMTP_PORT=587
SMTP_FROM='$smtp_from'
SMTP_REPLY_TO='$smtp_from'
SMTP_AUTH=true
SMTP_USER='$smtp_user'
SMTP_PASSWORD='$smtp_password'
SMTP_STARTTLS=true
# Demo: every source is simulated and marked "fake" in the results.
# For real answers empty these six values and run "up -d" again.
VIES_ADAPTER=fake-ok
BMF_ADAPTER=fake-ok
HFU_ADAPTER=fake-ok
FIRMENBUCH_ADAPTER=fake-ok
GISA_ADAPTER=fake-ok
FINANCIALS_SOURCE=fake
FIRMENBUCH_API_KEY=
GISA_API_KEY=
MONITORING_ALERT_EMAIL=
MONITORING_ALERTS_ENABLED=0
SETTINGS
  mv deploy.env.new deploy.env
  umask 022
  echo "deploy.env written."
fi

step "Building the images (a few minutes)"
sudo docker build -t ghcr.io/team-6-se/bizpartnercheck-backend:staging "$SOURCE_DIR/backend"
sudo docker build -t ghcr.io/team-6-se/bizpartnercheck-frontend:staging \
  --build-arg VITE_OIDC_AUTHORITY="https://$AUTH_DOMAIN/realms/bizpartnercheck" "$SOURCE_DIR/frontend"

step "Starting"
compose=(sudo docker compose --env-file deploy.env -f compose.deploy.yml)
"${compose[@]}" up -d

step "Waiting for the certificates and the services (up to 5 minutes)"
ready=""
for _ in $(seq 60); do
  if curl -fsS --max-time 5 -o /dev/null "https://$DOMAIN/" 2>/dev/null &&
    curl -fsS --max-time 5 -o /dev/null "https://$DOMAIN/api/v1/openapi.json" 2>/dev/null &&
    curl -fsS --max-time 5 -o /dev/null "https://$AUTH_DOMAIN/realms/bizpartnercheck/.well-known/openid-configuration" 2>/dev/null; then
    ready=yes
    break
  fi
  sleep 5
done
"${compose[@]}" ps
if [ -z "$ready" ]; then
  echo "Not everything answers yet. Last log lines:"
  "${compose[@]}" logs --tail 15 caddy backend keycloak
  fail "Check that ports 80 and 443 are open in the cloud firewall, then run this script again."
fi

echo
echo "Done: https://$DOMAIN"
echo "Next: register the demo organization (docs/demo-script.md, section 1.2)."
