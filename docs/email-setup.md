# Business e-mail (SCRUM-238, S10.1)

Every e-mail BizPartnerCheck sends comes from one business address on our own domain, e.g.
`no-reply@<our-domain>`, never from a personal or student address:

| E-mail | Sent by | When |
|---|---|---|
| Confirm your e-mail address | Keycloak | after registration (`/register`) |
| Set up your account (set password) | Keycloak | an org admin invites a user |
| Reset your password | Keycloak | "Forgot password?" on the sign-in page |
| Data source alert | backend | a source fails 3 times in a row or the BMF list is older than 24 h |

All of them use the same SMTP settings from `deploy.env`. Locally, Mailpit catches every e-mail
(http://localhost:8025), nothing leaves the computer.

## 1. Domain and mailbox

1. **Domain**: we need a domain we control (DNS records can be set), e.g. the product domain the app runs on.
2. **Mail provider**: any provider that sends with SMTP and supports DKIM works, either a business mailbox
   (e.g. Microsoft 365, Google Workspace, Zoho Mail) or a transactional e-mail service (e.g. Brevo, Mailgun,
   Amazon SES). Transactional services are made for automatic e-mails and usually deliver better.
3. Create the sender `no-reply@<our-domain>` and, for replies, a mailbox the team reads, e.g. `support@<our-domain>`.
4. Create SMTP credentials for the sender (an app password or SMTP key, not a personal password).

## 2. DNS records

Without these, Gmail and Outlook put our e-mails into spam or reject them. The provider shows the exact values;
they look like this:

| Record | Name | Value (example) | Purpose |
|---|---|---|---|
| TXT (SPF) | `@` | `v=spf1 include:<provider-spf-domain> -all` | which servers may send for the domain |
| TXT or CNAME (DKIM) | `<selector>._domainkey` | key from the provider | signs every e-mail |
| TXT (DMARC) | `_dmarc` | `v=DMARC1; p=quarantine; rua=mailto:support@<our-domain>` | what receivers do with e-mails that fail SPF/DKIM |

Only **one** SPF record per domain: if there is one already, add the `include:` to it. Start DMARC with
`p=none` for a few days if unsure, then use `p=quarantine`.

## 3. Server settings

In `deploy.env` on the server (secrets stay only there, never in the repository):

```bash
SMTP_HOST=<provider smtp host>
SMTP_PORT=587
SMTP_FROM=no-reply@<our-domain>
SMTP_REPLY_TO=support@<our-domain>
SMTP_AUTH=true
SMTP_USER=<smtp user>
SMTP_PASSWORD=<smtp password or key>
SMTP_STARTTLS=true
MONITORING_ALERT_EMAIL=support@<our-domain>
```

GitHub repository variable `LEGAL_CONTACT_EMAIL` (Settings → Secrets and variables → Actions → Variables):
`support@<our-domain>`. The deploy workflow builds it into the imprint, privacy notice and terms.

Then:

```bash
cd /opt/bizpartnercheck
docker compose --env-file deploy.env -f compose.deploy.yml up -d
# Keycloak reads the realm file only on its first start: apply the mail settings to the existing realm.
sh scripts/apply-keycloak-email.sh
```

The script also switches the realm to the BizPartnerCheck e-mail theme (subjects in English and German,
`infra/keycloak/themes/bizpartnercheck/email`). E-mails go out in the user's language (set at registration).

## 4. Test

1. Keycloak console → realm **bizpartnercheck** → *Realm settings* → *Email* → **Test connection**
   (sends to the e-mail address of the signed-in admin).
2. Register a test organisation with a Gmail and an Outlook address: the confirmation e-mail must arrive in the
   **inbox** with the sender "BizPartnerCheck &lt;no-reply@…&gt;" and the German or English subject.
3. Send one e-mail to the address shown on https://www.mail-tester.com: SPF, DKIM and DMARC must pass
   (score 9/10 or better).
4. Reply to one of the e-mails: the reply must reach `support@…`.

## Troubleshooting

| Symptom | Cause |
|---|---|
| "Failed to send email" in Keycloak | wrong host, port or credentials; port 587 needs `SMTP_STARTTLS=true` |
| E-mails in spam | SPF/DKIM/DMARC missing or the sender is not on the domain with those records |
| Old sender still used | `apply-keycloak-email.sh` not run after changing `deploy.env` |
| No monitoring alerts | `MONITORING_ALERT_EMAIL` empty or `MONITORING_ALERTS_ENABLED=0` |
