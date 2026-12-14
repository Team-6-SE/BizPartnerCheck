"""The error codes of every endpoint, for the OpenAPI document (SCRUM-215, T7.3.1).

Every error has the same body (app/errors.py):

    {"detail": {"code": "partner_not_found", "message": "...", "field": "vat_number"}}

Programs react to `code`; `message` is for people and can change (and is German
with Accept-Language: de). The codes below are the ones each endpoint can return
itself. Errors that come from sign-in, roles and the request format are added to
every endpoint by app/api_docs/__init__.py, so they are not repeated here.

When you add an api_error(...) to an endpoint, add its code here too;
tests/test_api_docs.py fails when a code is missing.
"""

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str = Field(
        description="Stable error code for programs, e.g. `partner_not_found`."
    )
    message: str = Field(description="What went wrong and what to do, for people.")
    field: str | None = Field(
        default=None,
        description="The request field that caused the error, when it is one field.",
    )


class ErrorResponse(BaseModel):
    """The body of every error response (4xx and 5xx)."""

    detail: ErrorDetail


# What each status code means for a caller (the description of the response).
STATUS_DESCRIPTIONS = {
    400: "The request was refused",
    401: "No valid access token: get a new one and send it as `Authorization: Bearer <token>`",
    403: "The token or user is not allowed to do this",
    404: "Not found (or belongs to another organisation)",
    409: "Not possible in the current state",
    422: "Invalid request: see `detail.field` and `detail.message`",
    429: "Too many requests: wait the number of seconds in the `Retry-After` header",
    503: "Temporarily not available: try again in a moment",
}

# An example message for every code (the real text can differ in details).
MESSAGES = {
    # Sign-in and access (every endpoint under /api/v1)
    "not_authenticated": "Please sign in.",
    "invalid_token": "The sign-in token is not valid.",
    "token_expired": "Your session has expired. Please sign in again.",
    "token_revoked": "This API token has been revoked.",
    "forbidden": "You do not have permission to do this.",
    "no_organization": "No organisation is assigned to your account. "
    "Contact your administrator.",
    "rate_limited": "Too many requests with this API token. Please wait 12 seconds.",
    "auth_unavailable": "Sign-in cannot be checked right now. "
    "Please try again in a moment.",
    "database_unavailable": "The database is not available. "
    "Please try again in a moment.",
    "invalid_request": "vat_number: Input should be a valid string",
    # Partners and checks
    "missing_identifier": "Please enter a VAT number (e.g. ATU12345678) "
    "or a company register number (e.g. 123456a).",
    "invalid_vat_format": "'ATU1234' is not a valid AT VAT number. "
    "Expected country code + number, e.g. ATU12345678.",
    "invalid_register_number_format": "'123' is not a valid company register number. "
    "Expected up to 6 digits and a letter, e.g. 123456a or FN 123456a.",
    "invalid_sort": "Partners can be sorted by: created_at, company_name, vat_number, "
    "company_register_number.",
    "duplicate_partner": "A partner with VAT number ATU12345678 already exists.",
    "identifier_locked": "The VAT number of a partner cannot be changed or removed, "
    "because its checks were made with it. To use another number, archive this "
    "partner and add it again.",
    "partner_not_found": "This partner does not exist.",
    "partner_archived": "This partner is archived. "
    "Restore it before checking it again.",
    "partner_mismatch": "The VAT number and the company register number belong to "
    "two different partners.",
    "ambiguous_partner": "Send either partner_id or the partner's numbers, not both.",
    "idempotency_key_reused": "This Idempotency-Key was already used for a "
    "different request.",
    "no_vat_number": "This partner has no VAT number, so VIES cannot check it.",
    "no_register_number": "This partner has no company register number, so the "
    "Firmenbuch cannot check it.",
    "organization_suspended": "This organization's subscription is suspended; "
    "checks cannot be started.",
    "organization_not_found": "Your organisation does not exist.",
    "unknown_trade": "Unknown trade: dachdecker. See GET /api/v1/trades.",
    "check_queue_unavailable": "Checks cannot start right now. "
    "Please try again in a moment.",
    "run_not_found": "This check run does not exist.",
    "run_running": "Notes can be added once the check has finished.",
    "empty_note": "Please write a note or choose a decision.",
    "evidence_not_found": "There is no evidence record for this check run.",
    "evidence_tampered": "The evidence record of this check run was changed, so no "
    "report can be made.",
    "invalid_date_range": "The start of the date range must be before its end.",
    "name_too_short": "Please enter at least 3 characters of the name.",
    "register_search_failed": "The company register could not be reached. "
    "Please try again.",
    "register_search_not_set_up": "The search in the company register is not set up "
    "on this server yet. Please enter the company register number instead.",
    # Organisation
    "organization_vat_taken": "Another organisation already uses this VAT number.",
    "delete_confirmation_mismatch": "Type the exact organisation name to confirm.",
    "organization_has_running_checks": "Wait until all checks have finished.",
    "organization_not_suspended": "Suspend before deletion.",
    "organization_has_users": "Remove or transfer users before deletion.",
    "organization_has_api_tokens": "Revoke the organisation's API tokens before "
    "deletion.",
    "import_running": "Another BMF import is running right now.",
    # Users, API tokens and registration
    "user_not_found": "User not found.",
    "user_exists": "This email is already in use.",
    "last_admin": "The last active organisation admin cannot be removed or demoted.",
    "platform_admin_protected": "Platform admins cannot be managed as organisation "
    "members.",
    "already_verified": "This user has already verified their email.",
    "invalid_email": "Enter a valid email address.",
    "invalid_name": "Name is required.",
    "invalid_role": "Unsupported role.",
    "role_not_configured": "Configure the organisation roles in Keycloak first.",
    "invitation_delivery_failed": "The invitation email could not be sent. Check "
    "the email server settings and try again.",
    "invitation_cleanup_failed": "Invitation setup failed and the new account could "
    "not be removed. Contact an administrator.",
    "user_directory_unavailable": "User management is temporarily unavailable.",
    "user_directory_too_large": "The user directory is too large to manage safely.",
    "token_not_found": "API token not found.",
    "too_many_tokens": "Your organisation already has 20 active tokens. Please "
    "revoke one you no longer need first.",
    "token_service_unavailable": "API tokens cannot be managed right now. "
    "Please try again in a moment.",
    "registration_rate_limit": "Too many registration attempts. "
    "Please try again later.",
    "registration_rejected": "Registration could not be completed.",
    "invalid_registration": "Company name and administrator name are required.",
    "email_already_registered": "This email address is already registered.",
    "duplicate_organization_vat": "An organization with this VAT number already "
    "exists.",
    "registration_unavailable": "Registration is temporarily unavailable. "
    "Please try again.",
}

# Codes that name a request field (detail.field), for the examples.
FIELDS = {
    "invalid_request": "vat_number",
    "missing_identifier": "vat_number",
    "invalid_vat_format": "vat_number",
    "invalid_register_number_format": "company_register_number",
    "invalid_sort": "sort_by",
    "duplicate_partner": "vat_number",
    "identifier_locked": "vat_number",
    "ambiguous_partner": "partner_id",
    "no_vat_number": "vat_number",
    "no_register_number": "company_register_number",
    "unknown_trade": "required_trades",
    "organization_vat_taken": "vat_number",
    "delete_confirmation_mismatch": "confirm_name",
    "invalid_email": "email",
    "invalid_name": "name",
    "invalid_role": "role",
    "email_already_registered": "email",
    "duplicate_organization_vat": "vat_number",
}

_USER_DIRECTORY = {
    404: ("user_not_found",),
    503: ("user_directory_unavailable", "user_directory_too_large"),
}
_SINGLE_CHECK = {
    403: ("organization_suspended",),
    404: ("partner_not_found", "organization_not_found"),
    409: ("partner_archived",),
}

# (method, path) -> {status: codes}. Every operation of the API is listed, also
# those without errors of their own, so a new endpoint cannot be forgotten.
ENDPOINT_ERRORS: dict[tuple[str, str], dict[int, tuple[str, ...]]] = {
    ("GET", "/api/v1/admin/monitoring/sources"): {},
    # Check API for ERP software
    ("POST", "/api/v1/checks"): {
        403: ("organization_suspended",),
        404: ("partner_not_found", "organization_not_found"),
        409: ("partner_archived", "partner_mismatch", "idempotency_key_reused"),
        422: (
            "missing_identifier",
            "invalid_vat_format",
            "invalid_register_number_format",
            "ambiguous_partner",
            "unknown_trade",
        ),
        503: ("check_queue_unavailable",),
    },
    ("GET", "/api/v1/checks/{check_id}"): {404: ("run_not_found",)},
    # Partners
    ("POST", "/api/v1/partners"): {
        409: ("duplicate_partner",),
        422: (
            "missing_identifier",
            "invalid_vat_format",
            "invalid_register_number_format",
        ),
    },
    ("GET", "/api/v1/partners"): {422: ("invalid_sort",)},
    ("GET", "/api/v1/partners/archived"): {},
    ("GET", "/api/v1/partners/{partner_id}"): {404: ("partner_not_found",)},
    ("PATCH", "/api/v1/partners/{partner_id}"): {
        404: ("partner_not_found",),
        409: ("duplicate_partner", "identifier_locked"),
        422: ("invalid_vat_format", "invalid_register_number_format"),
    },
    ("GET", "/api/v1/partners/{partner_id}/checks"): {404: ("partner_not_found",)},
    ("PATCH", "/api/v1/partners/{partner_id}/archive"): {404: ("partner_not_found",)},
    ("PATCH", "/api/v1/partners/{partner_id}/restore"): {404: ("partner_not_found",)},
    ("POST", "/api/v1/partners/{partner_id}/checks/vies"): {
        **_SINGLE_CHECK,
        409: ("partner_archived", "no_vat_number"),
    },
    ("POST", "/api/v1/partners/{partner_id}/checks/bmf"): _SINGLE_CHECK,
    ("POST", "/api/v1/partners/{partner_id}/checks/hfu"): {
        **_SINGLE_CHECK,
        409: ("partner_archived", "no_vat_number"),
    },
    ("POST", "/api/v1/partners/{partner_id}/checks/firmenbuch"): {
        **_SINGLE_CHECK,
        409: ("partner_archived", "no_register_number"),
    },
    ("POST", "/api/v1/partners/{partner_id}/checks/gisa"): {
        **_SINGLE_CHECK,
        409: ("partner_archived", "no_register_number"),
    },
    ("GET", "/api/v1/register-search"): {
        422: ("name_too_short",),
        503: ("register_search_failed", "register_search_not_set_up"),
    },
    # Check runs, history, notes and reports
    ("POST", "/api/v1/partners/{partner_id}/runs"): {
        403: ("organization_suspended",),
        404: ("partner_not_found", "organization_not_found"),
        409: ("partner_archived",),
        422: ("unknown_trade",),
        503: ("check_queue_unavailable",),
    },
    ("GET", "/api/v1/runs/{run_id}"): {404: ("run_not_found",)},
    ("GET", "/api/v1/runs/{run_id}/evidence"): {404: ("evidence_not_found",)},
    ("GET", "/api/v1/runs/{run_id}/evidence/verify"): {404: ("evidence_not_found",)},
    ("GET", "/api/v1/runs/{run_id}/report.pdf"): {
        404: ("evidence_not_found",),
        409: ("evidence_tampered",),
    },
    ("GET", "/api/v1/runs/{run_id}/notes"): {404: ("run_not_found",)},
    ("POST", "/api/v1/runs/{run_id}/notes"): {
        404: ("run_not_found",),
        409: ("run_running",),
        422: ("empty_note",),
    },
    ("GET", "/api/v1/trades"): {},
    ("GET", "/api/v1/history"): {422: ("invalid_date_range",)},
    ("GET", "/api/v1/history/users"): {},
    # Account and organisation
    ("GET", "/api/v1/me"): {},
    ("GET", "/api/v1/organization"): {404: ("organization_not_found",)},
    ("PUT", "/api/v1/organization"): {
        404: ("organization_not_found",),
        409: ("organization_vat_taken",),
        422: ("invalid_vat_format",),
    },
    ("GET", "/api/v1/organization/export"): {404: ("organization_not_found",)},
    ("POST", "/api/v1/organization/delete"): {
        404: ("organization_not_found",),
        409: ("organization_has_running_checks",),
        422: ("delete_confirmation_mismatch",),
        503: ("user_directory_unavailable", "token_service_unavailable"),
    },
    ("GET", "/api/v1/security-events"): {},
    ("GET", "/api/v1/security-events/export"): {},
    # Users
    ("GET", "/api/v1/users"): _USER_DIRECTORY,
    ("POST", "/api/v1/users/invitations"): {
        409: ("user_exists",),
        422: ("invalid_email", "invalid_name", "invalid_role"),
        503: (
            "user_directory_unavailable",
            "role_not_configured",
            "invitation_delivery_failed",
            "invitation_cleanup_failed",
        ),
    },
    ("POST", "/api/v1/users/{user_id}/resend-invitation"): {
        403: ("platform_admin_protected",),
        404: ("user_not_found",),
        409: ("already_verified",),
        503: ("user_directory_unavailable", "invitation_delivery_failed"),
    },
    ("PATCH", "/api/v1/users/{user_id}/role"): {
        403: ("platform_admin_protected",),
        404: ("user_not_found",),
        409: ("last_admin",),
        422: ("invalid_role",),
        503: (
            "user_directory_unavailable",
            "user_directory_too_large",
            "role_not_configured",
        ),
    },
    ("PATCH", "/api/v1/users/{user_id}/status"): {
        403: ("platform_admin_protected",),
        404: ("user_not_found",),
        409: ("last_admin",),
        503: ("user_directory_unavailable", "user_directory_too_large"),
    },
    ("DELETE", "/api/v1/users/{user_id}"): {
        403: ("platform_admin_protected",),
        404: ("user_not_found",),
        409: ("last_admin",),
        503: ("user_directory_unavailable", "user_directory_too_large"),
    },
    # API tokens
    ("GET", "/api/v1/api-tokens"): {},
    ("POST", "/api/v1/api-tokens"): {
        409: ("too_many_tokens",),
        503: ("token_service_unavailable",),
    },
    ("POST", "/api/v1/api-tokens/{token_id}/revoke"): {
        404: ("token_not_found",),
        503: ("token_service_unavailable",),
    },
    # Platform administration
    ("GET", "/api/v1/admin/organizations"): {
        503: ("user_directory_unavailable", "user_directory_too_large"),
    },
    ("PATCH", "/api/v1/admin/organizations/{organization_id}/status"): {
        404: ("organization_not_found",),
        503: ("user_directory_unavailable", "user_directory_too_large"),
    },
    ("POST", "/api/v1/admin/organizations/{organization_id}/delete"): {
        404: ("organization_not_found",),
        409: (
            "organization_not_suspended",
            "organization_has_users",
            "organization_has_api_tokens",
            "organization_has_running_checks",
        ),
        422: ("delete_confirmation_mismatch",),
        503: ("user_directory_unavailable", "user_directory_too_large"),
    },
    ("GET", "/api/v1/admin/bmf/status"): {},
    ("POST", "/api/v1/admin/bmf/import"): {409: ("import_running",)},
    # Without a token
    ("POST", "/api/v1/registration"): {
        400: ("registration_rejected",),
        409: ("email_already_registered", "duplicate_organization_vat"),
        422: ("invalid_registration", "invalid_email", "invalid_vat_format"),
        429: ("registration_rate_limit",),
        503: ("registration_unavailable",),
    },
    ("GET", "/health"): {},
    ("GET", "/ready"): {503: ("database_unavailable",)},
}
