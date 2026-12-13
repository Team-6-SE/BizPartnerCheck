"""Example requests and answers for the OpenAPI document (SCRUM-215, T7.3.1).

SCHEMA_EXAMPLES belong to a schema (e.g. PartnerRead) and are used wherever the
schema is the body of a request or a response. OPERATION_EXAMPLES are for
answers that have no schema of their own (dicts, files) or need another example.

All ids, numbers and names are made up. tests/test_api_docs.py checks every example
against its schema, so a field added to a model must be added here too.
"""

from typing import Any

ORGANIZATION_ID = "00000000-0000-0000-0000-000000000001"
PARTNER_ID = "3f2b6c1e-8d4a-4c5e-9a7b-2e1f0d9c8b7a"
RUN_ID = "6f1c2a3b-4d5e-4f60-8a9b-0c1d2e3f4a5b"
PREVIOUS_RUN_ID = "5e0b1a2c-3d4e-4f5a-9b8c-7d6e5f4a3b2c"
USER_ID = "8c7b6a5d-4e3f-4a1b-9c0d-1e2f3a4b5c6d"
TOKEN_ID = "2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c6d"
# The Keycloak service account of the API token (the "sub" of its access tokens).
SERVICE_ACCOUNT_ID = "9f8e7d6c-5b4a-4c3d-8e2f-1a0b9c8d7e6f"
STARTED = "2026-12-10T09:30:00.120000Z"
FINISHED = "2026-12-10T09:30:04.870000Z"

VIES_RESULT: dict[str, Any] = {
    "id": "a76a3c17-37cf-4701-afcd-db17b6e46b40",
    "source": "VIES",
    "status": "OK",
    "checked_at": "2026-12-10T09:30:01.410000Z",
    "message": "VIES confirms that this VAT number is valid.",
    "company_name": "Muster Bau GmbH",
    "data_as_of": None,
    "address": "Hauptstrasse 1\nAT-3100 St. Pölten",
    "consultation_number": "WAPIAAAAZ1x2y3z4",
    "register_details": None,
    "licences": None,
}
BMF_RESULT: dict[str, Any] = {
    "id": "d1ab20f6-1db8-44b4-82a2-d0f3e70c2112",
    "source": "BMF",
    "status": "OK",
    "checked_at": "2026-12-10T09:30:00.980000Z",
    "message": "This partner is not on the BMF list of fake companies. "
    "Compared: VAT number, company register number and company name.",
    "company_name": None,
    "data_as_of": "2026-12-10T06:00:12Z",
    "address": None,
    "consultation_number": None,
    "register_details": None,
    "licences": None,
}
HFU_RESULT: dict[str, Any] = {
    "id": "1a3420d5-d265-4c89-897e-63b80db1a8a8",
    "source": "HFU",
    "status": "OK",
    "checked_at": "2026-12-10T09:30:02.050000Z",
    "message": "This partner (Muster Bau GmbH) is on the HFU list as employer: no "
    "withholding for contractor liability (Auftraggeberhaftung) is needed on "
    "payments.",
    "company_name": "Muster Bau GmbH",
    "data_as_of": None,
    "address": None,
    "consultation_number": None,
    "register_details": None,
    "licences": None,
}
FIRMENBUCH_RESULT: dict[str, Any] = {
    "id": "91eab4d8-e3f9-4a75-b1a9-ec98eb95c1b1",
    "source": "FIRMENBUCH",
    "status": "OK",
    "checked_at": "2026-12-10T09:30:03.300000Z",
    "message": "Muster Bau GmbH is registered in the Firmenbuch under FN 123456a as "
    "of 10 Dec 2026 (Gesellschaft mit beschränkter Haftung, seat St. Pölten). No "
    "deletion, insolvency or liquidation is recorded.",
    "company_name": "Muster Bau GmbH",
    "data_as_of": None,
    "address": "Rathausplatz 6\n3100 St. Pölten",
    "consultation_number": None,
    "register_details": {
        "found": True,
        "register_number": "123456a",
        "legal_form": "Gesellschaft mit beschränkter Haftung",
        "seat": "St. Pölten",
        "flags": [],
        "persons": [
            {
                "name": "Maria Muster",
                "role": "GESCHÄFTSFÜHRER/IN (handelsrechtlich)",
                "since": "2020-01-15",
            }
        ],
    },
    "licences": None,
}
GISA_RESULT: dict[str, Any] = {
    "id": "50361ba7-f4df-40a3-8d05-73492a3733ed",
    "source": "GISA",
    "status": "OK",
    "checked_at": "2026-12-10T09:30:04.800000Z",
    "message": "GISA lists 1 active licence for FN 123456a: Baumeister. Please check "
    "that they cover the planned work.",
    "company_name": None,
    "data_as_of": None,
    "address": None,
    "consultation_number": None,
    "register_details": None,
    "licences": [
        {
            "gisa_number": "12345678",
            "trade": "Baumeister",
            "trade_key": "100",
            "state": "active",
            "start": "2018-04-01",
            "end": None,
            "suspended_since": None,
            "authority": "Magistrat der Stadt St. Pölten",
            "location": "Rathausplatz 6, 3100 St. Pölten",
            "manager_name": "Ing. Maria Muster",
            "manager_since": "2018-04-01",
        }
    ],
}
RESULTS = [VIES_RESULT, BMF_RESULT, HFU_RESULT, FIRMENBUCH_RESULT, GISA_RESULT]
SOURCES = ["VIES", "BMF", "HFU", "FIRMENBUCH", "GISA"]
DISCLAIMER = (
    "This result is information only. It shows what the official sources said at "
    "the time of the check. The decision whether to work with this partner stays "
    "with you."
)
SUMMARY = (
    "No problems were found by VIES, the BMF list, the HFU list, the Firmenbuch "
    "and GISA."
)

FINISHED_RUN: dict[str, Any] = {
    "id": RUN_ID,
    "partner_id": PARTNER_ID,
    "status": "complete",
    "sources": SOURCES,
    "started_at": STARTED,
    "finished_at": FINISHED,
    "started_by_name": "API token: SAP",
    "results": RESULTS,
    "overall": {
        "level": "GREEN",
        "summary": SUMMARY,
        "reasons": [
            {"source": source, "status": "OK", "level": "GREEN"} for source in SOURCES
        ],
        "not_checked": [],
        "disclaimer": DISCLAIMER,
    },
    "previous_run_id": PREVIOUS_RUN_ID,
    "changes": [{"source": "HFU", "previous_status": "FINDING", "status": "OK"}],
    "required_trades": ["baumeister"],
    "required_licences": [
        {
            "trade": "baumeister",
            "name": "Baumeister",
            "label": "Master builder",
            "state": "held",
            "explanation": "GISA lists an active licence for this trade.",
            "licences": [GISA_RESULT["licences"][0]],
        }
    ],
}
RUNNING_RUN: dict[str, Any] = {
    **FINISHED_RUN,
    "status": "running",
    "finished_at": None,
    "results": [BMF_RESULT],
    "overall": None,
    "changes": [],
    "required_licences": [],
}

LINKS = {
    "self": f"/api/v1/checks/{RUN_ID}",
    "partner": f"/api/v1/partners/{PARTNER_ID}",
    "history": f"/api/v1/history?partner_id={PARTNER_ID}",
    "report_pdf": f"/api/v1/runs/{RUN_ID}/report.pdf",
}
CHECK_FINISHED = {
    "check_id": RUN_ID,
    "partner_id": PARTNER_ID,
    "status": "complete",
    "partner_created": False,
    "links": LINKS,
    "run": FINISHED_RUN,
}
CHECK_STARTED = {
    **CHECK_FINISHED,
    "status": "running",
    "partner_created": True,
    "run": RUNNING_RUN,
}

PARTNER: dict[str, Any] = {
    "id": PARTNER_ID,
    "vat_number": "ATU12345678",
    "company_register_number": "123456a",
    "company_name": "Muster Bau GmbH",
    "is_archived": False,
    "created_at": "2026-11-02T14:05:31.000000Z",
    "updated_at": "2026-11-02T14:05:31.000000Z",
    "latest_vies_check": VIES_RESULT,
    "latest_bmf_check": BMF_RESULT,
    "latest_hfu_check": HFU_RESULT,
    "latest_firmenbuch_check": FIRMENBUCH_RESULT,
    "latest_gisa_check": GISA_RESULT,
    "latest_overall": {
        "run_id": RUN_ID,
        "level": "GREEN",
        "summary": SUMMARY,
        "finished_at": FINISHED,
    },
}
NEW_PARTNER: dict[str, Any] = {
    **PARTNER,
    "latest_vies_check": None,
    "latest_bmf_check": None,
    "latest_hfu_check": None,
    "latest_firmenbuch_check": None,
    "latest_gisa_check": None,
    "latest_overall": None,
}

TOKEN: dict[str, Any] = {
    "id": TOKEN_ID,
    "name": "SAP",
    "scope": "checker",
    "client_id": f"api-token-{TOKEN_ID}",
    "created_by": "Anna Admin",
    "created_at": "2026-12-01T08:00:00Z",
    "expires_at": "2027-03-01T08:00:00Z",
    "last_used_at": "2026-12-10T09:30:00Z",
    "revoked_at": None,
    "status": "active",
}

USER: dict[str, Any] = {
    "id": USER_ID,
    "email": "max.muster@example.com",
    "name": "Max Muster",
    "role": "checker",
    "enabled": True,
    "email_verified": True,
}

ORGANIZATION_SUMMARY: dict[str, Any] = {
    "id": ORGANIZATION_ID,
    "name": "Beispiel Bauträger GmbH",
    "created_at": "2026-10-01T10:00:00Z",
    "status": "active",
    "user_count": 4,
    "check_count": 312,
}

DELETED_COUNTS = {
    "notes": 12,
    "results": 1560,
    "evidence_records": 312,
    "runs": 312,
    "partners": 48,
    "api_tokens": 2,
    "security_events": 950,
}

BMF_IMPORT: dict[str, Any] = {
    "started_at": "2026-12-10T06:00:00Z",
    "finished_at": "2026-12-10T06:00:12Z",
    "status": "SUCCESS",
    "trigger": "schedule",
    "started_by": None,
    "entries_in_feed": 1184,
    "entries_added": 3,
    "entries_removed": 1,
    "error": None,
}

SCHEMA_EXAMPLES: dict[str, Any] = {
    "MonitoringResponse": {
        "checked_at": "2026-12-13T10:00:00Z",
        "sources": [
            {
                "source": "VIES",
                "status": "healthy",
                "last_success": "2026-12-13T09:55:00Z",
                "last_error": None,
                "last_checked": "2026-12-13T09:55:00Z",
                "data_age_hours": 0.08,
                "consecutive_failures": 0,
                "alert": False,
            }
        ],
    },
    # Requests
    "CheckRequest": {
        "vat_number": "ATU12345678",
        "company_register_number": "FN 123456a",
        "company_name": "Muster Bau GmbH",
        "required_trades": ["baumeister"],
    },
    "PartnerCreate": {
        "vat_number": "ATU12345678",
        "company_register_number": "123456a",
        "company_name": "Muster Bau GmbH",
    },
    "PartnerUpdate": {"company_name": "Muster Bau GmbH"},
    "RunOptions": {"required_trades": ["baumeister", "elektrotechnik"]},
    "NoteCreate": {"decision": "APPROVED", "text": "Licence confirmed by phone."},
    "OrganizationUpdate": {"vat_number": "ATU87654321"},
    "DeleteConfirmation": {"confirm_name": "Beispiel Bauträger GmbH"},
    "InviteUser": {
        "email": "max.muster@example.com",
        "name": "Max Muster",
        "role": "checker",
    },
    "ChangeRole": {"role": "reviewer"},
    "ChangeStatus": {"enabled": False},
    "CreateToken": {"name": "SAP", "scope": "checker", "expires_in_days": 90},
    "StatusUpdate": {"suspended": True},
    "RegistrationRequest": {
        "company_name": "Beispiel Bauträger GmbH",
        "admin_name": "Anna Admin",
        "email": "anna.admin@example.com",
        "vat_number": "ATU87654321",
        "website": "",
    },
    # Responses
    "CheckAccepted": CHECK_FINISHED,
    "RunRead": FINISHED_RUN,
    "CheckRead": VIES_RESULT,
    "PartnerRead": PARTNER,
    "PartnerPage": {
        "items": [PARTNER],
        "total": 1,
        "page": 1,
        "page_size": 20,
        "total_pages": 1,
    },
    "TradeOut": {"id": "baumeister", "name": "Baumeister", "label": "Master builder"},
    "SearchOut": {
        "name": "Muster Bau",
        "matches": [
            {
                "register_number": "123456a",
                "name": "Muster Bau GmbH",
                "seat": "St. Pölten",
                "legal_form": "Gesellschaft mit beschränkter Haftung",
                "court": "Landesgericht St. Pölten",
                "status": "active",
            }
        ],
        "unclear": False,
        "truncated": False,
        "fake": False,
    },
    "HistoryPage": {
        "items": [
            {
                "id": RUN_ID,
                "partner_id": PARTNER_ID,
                "company_name": "Muster Bau GmbH",
                "vat_number": "ATU12345678",
                "company_register_number": "123456a",
                "partner_archived": False,
                "status": "complete",
                "sources": SOURCES,
                "started_at": STARTED,
                "finished_at": FINISHED,
                "started_by": SERVICE_ACCOUNT_ID,
                "started_by_name": "API token: SAP",
                "overall_level": "GREEN",
                "overall_summary": SUMMARY,
            }
        ],
        "total": 1,
        "page": 1,
        "page_size": 20,
        "total_pages": 1,
    },
    "HistoryUser": {"id": USER_ID, "name": "Max Muster"},
    "NoteRead": {
        "id": "4b3a2c1d-0e9f-4a8b-8c7d-6e5f4a3b2c1d",
        "run_id": RUN_ID,
        "decision": "APPROVED",
        "text": "Licence confirmed by phone.",
        "author": {
            "type": "user",
            "id": USER_ID,
            "name": "Max Muster",
            "email": "max.muster@example.com",
        },
        "created_at": "2026-12-10T10:02:44Z",
    },
    "EvidenceRead": {
        "id": "0e2f9232-d442-4070-89c2-1fb541a40d68",
        "run_id": RUN_ID,
        "recorded_at": FINISHED,
        "hash_algorithm": "sha256",
        "content_hash": "a4904290588450350b7294893d8a9d9f2ef2f661e19cb953ed5eebdf81cb76c8",
        "canonical_json": '{"finished_at":"2026-12-10T09:30:04.870000Z","inputs":{...}}',
        "content": {
            "run_id": RUN_ID,
            "organization_id": ORGANIZATION_ID,
            "finished_at": FINISHED,
            "inputs": {
                "vat_number": "ATU12345678",
                "company_register_number": "123456a",
                "company_name": "Muster Bau GmbH",
                "requester_vat_number": "ATU87654321",
            },
            "...": "the sources' answers and the overall result",
        },
    },
    "VerificationRead": {
        "valid": True,
        "hash_valid": True,
        "matches_stored_run": True,
        "stored_hash": "a4904290588450350b7294893d8a9d9f2ef2f661e19cb953ed5eebdf81cb76c8",
        "computed_hash": "a4904290588450350b7294893d8a9d9f2ef2f661e19cb953ed5eebdf81cb76c8",
        "differences": [],
    },
    "OrganizationRead": {
        "id": ORGANIZATION_ID,
        "name": "Beispiel Bauträger GmbH",
        "vat_number": "ATU87654321",
        "retention_years": 7,
    },
    "DeletedRead": {
        "message": "Organization deleted.",
        "deleted": DELETED_COUNTS,
        "users_removed": 4,
        "users_not_removed": 0,
    },
    "SecurityEventPage": {
        "items": [
            {
                "id": "7d6c5b4a-3e2f-4a1b-9c8d-7e6f5a4b3c2d",
                "occurred_at": "2026-12-01T08:00:00Z",
                "event_type": "API_TOKEN_CREATED",
                "summary": 'API token "SAP" created (checker).',
                "actor_email": "anna.admin@example.com",
                "subject_email": None,
                "ip_address": "203.0.113.17",
                "source": "app",
            }
        ],
        "next_cursor": None,
        "sync": {"ok": True, "message": None, "imported": 0},
    },
    "BmfStatusRead": {
        "last_successful_import": BMF_IMPORT,
        "last_import": BMF_IMPORT,
        "entries_on_list": 1184,
    },
    "TokenOut": TOKEN,
    "CreatedTokenOut": {
        **TOKEN,
        "last_used_at": None,
        "client_secret": "q7Zp3vN9xK2mR8tW5yB1cD4fG6hJ0lA",
        "token_url": "https://auth.example.com/realms/bizpartnercheck/protocol/"
        "openid-connect/token",
    },
    "OrganizationSummary": ORGANIZATION_SUMMARY,
}

# (method, path) -> {status: example}, for answers without a schema of their own,
# and where an operation needs a different example than its schema's.
OPERATION_EXAMPLES: dict[tuple[str, str], dict[int, Any]] = {
    ("POST", "/api/v1/checks"): {202: CHECK_STARTED, 200: CHECK_FINISHED},
    ("POST", "/api/v1/partners/{partner_id}/runs"): {202: RUNNING_RUN},
    ("POST", "/api/v1/partners"): {201: NEW_PARTNER},
    ("GET", "/api/v1/me"): {
        200: {
            "id": SERVICE_ACCOUNT_ID,
            "email": None,
            "name": "API token: SAP",
            "roles": ["checker", "default-roles-bizpartnercheck"],
        }
    },
    ("GET", "/health"): {200: {"status": "ok"}},
    ("GET", "/ready"): {200: {"status": "ready"}},
    ("GET", "/api/v1/users"): {200: [USER]},
    ("POST", "/api/v1/users/invitations"): {
        201: {**USER, "email_verified": False},
    },
    ("POST", "/api/v1/users/{user_id}/resend-invitation"): {
        200: {"message": "Invitation sent."}
    },
    ("PATCH", "/api/v1/users/{user_id}/role"): {200: {**USER, "role": "reviewer"}},
    ("PATCH", "/api/v1/users/{user_id}/status"): {200: {**USER, "enabled": False}},
    ("DELETE", "/api/v1/users/{user_id}"): {200: {"message": "User removed."}},
    ("POST", "/api/v1/api-tokens/{token_id}/revoke"): {
        200: {**TOKEN, "revoked_at": "2026-12-10T11:00:00Z", "status": "revoked"},
    },
    ("PATCH", "/api/v1/admin/organizations/{organization_id}/status"): {
        200: {**ORGANIZATION_SUMMARY, "status": "suspended"},
    },
    ("POST", "/api/v1/admin/organizations/{organization_id}/delete"): {
        200: {"message": "Organization deleted."}
    },
    ("POST", "/api/v1/registration"): {
        201: {
            "message": "Registration received. Your account will be activated "
            "after email verification."
        }
    },
    ("GET", "/api/v1/security-events/export"): {
        200: "time_utc,event,summary,actor,concerns,ip_address,source\n"
        '2026-12-01T08:00:00+00:00,API_TOKEN_CREATED,"API token ""SAP"" created '
        '(checker).",anna.admin@example.com,,203.0.113.17,app\n'
    },
}

# Answers that are files, not JSON: (method, path) -> (media type, description).
FILE_RESPONSES: dict[tuple[str, str], tuple[str, str]] = {
    ("GET", "/api/v1/runs/{run_id}/report.pdf"): (
        "application/pdf",
        "The PDF report (file name check-report-....pdf, or pruefbericht-....pdf "
        "with lang=de)",
    ),
    ("GET", "/api/v1/organization/export"): (
        "application/zip",
        "ZIP with checks.json, checks.csv and one PDF report per check",
    ),
    ("GET", "/api/v1/security-events/export"): (
        "text/csv",
        "The filtered security log as CSV, newest first (at most 10,000 rows)",
    ),
}

# Several request examples for one operation: (method, path) -> {name: example}.
REQUEST_EXAMPLES: dict[tuple[str, str], dict[str, dict[str, Any]]] = {
    ("POST", "/api/v1/checks"): {
        "numbers": {
            "summary": "By the partner's numbers (found or created)",
            "value": SCHEMA_EXAMPLES["CheckRequest"],
        },
        "vat_only": {
            "summary": "By VAT number only",
            "value": {"vat_number": "ATU12345678", "company_name": "Muster Bau GmbH"},
        },
        "partner_id": {
            "summary": "A partner you already know, by its id",
            "value": {"partner_id": PARTNER_ID},
        },
    },
}
