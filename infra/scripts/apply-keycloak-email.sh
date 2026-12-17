#!/bin/sh
# Applies the mail settings from deploy.env to an existing Keycloak realm (SCRUM-238).
#
# Keycloak reads the realm file only on its first start, so a server set up earlier keeps
# its old mail settings. Run this after changing SMTP_* in deploy.env:
#
#   cd /opt/bizpartnercheck
#   docker compose --env-file deploy.env -f compose.deploy.yml up -d keycloak
#   sh scripts/apply-keycloak-email.sh
#
# Then send a test e-mail: Keycloak console → realm bizpartnercheck → Realm settings →
# Email → Test connection (docs/email-setup.md).
set -eu
cd "$(dirname "$0")/.."

docker compose --env-file deploy.env -f compose.deploy.yml exec -T keycloak sh -c '
  set -eu
  kcadm=/opt/keycloak/bin/kcadm.sh
  $kcadm config credentials --server http://localhost:8080 --realm master \
    --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" >/dev/null
  $kcadm update realms/bizpartnercheck \
    -s emailTheme=bizpartnercheck \
    -s "smtpServer.host=$SMTP_HOST" \
    -s "smtpServer.port=$SMTP_PORT" \
    -s "smtpServer.from=$SMTP_FROM" \
    -s "smtpServer.fromDisplayName=BizPartnerCheck" \
    -s "smtpServer.replyTo=${SMTP_REPLY_TO:-}" \
    -s "smtpServer.replyToDisplayName=BizPartnerCheck Support" \
    -s "smtpServer.auth=$SMTP_AUTH" \
    -s "smtpServer.user=${SMTP_USER:-}" \
    -s "smtpServer.password=${SMTP_PASSWORD:-}" \
    -s "smtpServer.starttls=$SMTP_STARTTLS" \
    -s "smtpServer.ssl=false"
  echo "Mail settings of realm bizpartnercheck updated: sender $SMTP_FROM via $SMTP_HOST:$SMTP_PORT"
'
