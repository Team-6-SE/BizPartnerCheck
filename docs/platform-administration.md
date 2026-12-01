# Platform administration (SCRUM-50)

Platform administrators manage customer organization subscriptions from **Organizations** in the application.
The API requires the `platform-admin` realm role; hiding the page in the frontend is not the authorization check.

## Subscription status

An organization can be active or suspended. Suspending blocks new checks for its members while preserving their
read access. Reactivation restores normal access. Each actual status transition writes an append-only
`ORGANIZATION_SUSPENDED` or `ORGANIZATION_REACTIVATED` event to `security_events`, including the actor and the
organization ID and name.

## Deleting an organization

Deletion is intentionally restricted. The organization must be suspended, its exact name must be typed, it must
have no Keycloak users, and it must have no running checks. The action removes its partners, check runs, check
results, evidence records, and organization-scoped security events in one database transaction. Evidence records
are removed before their referenced check runs, with the transaction-local append-only override enabled only for
this deletion.

The deletion also records an `ORGANIZATION_DELETED` platform audit event in `security_events`. That event has no
organization foreign key and contains the deleted organization's ID and name in its details, so it remains
available for audit after the organization row and its organization-scoped events are removed.

The API is under `/api/v1/admin/organizations`. It is registered in the normal authenticated API; requests must
use a valid platform administrator access token.
