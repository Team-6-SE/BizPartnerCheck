"""Access control over the whole API (SCRUM-240, S10.3 security review).

The endpoints are read from the OpenAPI document, so a new endpoint is covered without
touching this file: it must need a token, keep reviewers read-only, keep admin pages for
admins, and never show or change another organisation's data. docs/security-review.md
explains the rules.
"""

import re
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import ApiToken, Organization
from app.main import app
from app.tenancy import TEST_ORGANIZATION_ID
from tests.test_api_tokens import api_token_header

PUBLIC = {("POST", "/api/v1/registration")}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Pages of the organisation admin: users, API tokens, organisation settings, export,
# deletion and the security log.
ORG_ADMIN_ONLY = (
    re.compile(r"^/api/v1/users"),
    re.compile(r"^/api/v1/api-tokens"),
    re.compile(r"^/api/v1/security-events"),
    re.compile(r"^/api/v1/organization/(export|delete)$"),
    re.compile(r"^PUT /api/v1/organization$"),
)
PLATFORM_ONLY = re.compile(r"^/api/v1/admin/")
VAT = "ATU12345678"


def endpoints() -> list[tuple[str, str]]:
    """Every (method, path) of the API as the OpenAPI document lists it."""
    found = []
    for path, operations in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/"):
            continue
        for method in operations:
            if method in ("get", "post", "put", "patch", "delete"):
                found.append((method.upper(), path))
    return sorted(found)


ENDPOINTS = endpoints()
PRIVATE = [e for e in ENDPOINTS if e not in PUBLIC]


def org_admin_only(method: str, path: str) -> bool:
    return any(
        rule.search(path) or rule.search(f"{method} {path}") for rule in ORG_ADMIN_ONLY
    )


def fill(path: str, ids: dict[str, str] | None = None) -> str:
    """The path with every {parameter} set: a given id, else a random UUID."""
    ids = ids or {}
    return re.sub(r"\{(\w+)\}", lambda m: ids.get(m.group(1), str(uuid.uuid4())), path)


def call(client: TestClient, method: str, path: str, headers: dict[str, str]):
    body = {} if method in WRITE_METHODS else None
    return client.request(method, path, headers=headers, json=body)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_the_api_has_endpoints_to_check() -> None:
    # Guards the tests below against an empty list (e.g. a changed OpenAPI URL).
    assert len(PRIVATE) > 40


@pytest.mark.parametrize(("method", "path"), PRIVATE)
def test_every_endpoint_needs_a_token(
    anonymous_client: TestClient, method: str, path: str
) -> None:
    response = call(anonymous_client, method, fill(path), {})

    assert response.status_code == 401, response.text


@pytest.mark.parametrize(("method", "path"), PRIVATE)
def test_a_broken_token_is_refused_everywhere(
    anonymous_client: TestClient, tokens, method: str, path: str
) -> None:
    forged = tokens.make(
        key=_other_key(), extra={"realm_access": {"roles": ["org-admin"]}}
    )

    response = call(anonymous_client, method, fill(path), bearer(forged))

    assert response.status_code == 401, response.text


@pytest.mark.parametrize(
    ("method", "path"), [e for e in PRIVATE if e[0] in WRITE_METHODS]
)
def test_reviewers_cannot_change_anything(
    anonymous_client: TestClient, tokens, method: str, path: str
) -> None:
    reviewer = bearer(tokens.make(extra={"realm_access": {"roles": ["reviewer"]}}))

    response = call(anonymous_client, method, fill(path), reviewer)

    assert response.status_code == 403, response.text


@pytest.mark.parametrize(("method", "path"), [e for e in PRIVATE if org_admin_only(*e)])
def test_checkers_cannot_open_admin_pages(
    anonymous_client: TestClient, tokens, method: str, path: str
) -> None:
    checker = bearer(tokens.make(extra={"realm_access": {"roles": ["checker"]}}))

    response = call(anonymous_client, method, fill(path), checker)

    assert response.status_code == 403, response.text


@pytest.mark.parametrize(
    ("method", "path"), [e for e in PRIVATE if PLATFORM_ONLY.search(e[1])]
)
def test_only_platform_admins_reach_the_platform_pages(
    anonymous_client: TestClient, tokens, method: str, path: str
) -> None:
    org_admin = bearer(tokens.make(extra={"realm_access": {"roles": ["org-admin"]}}))

    response = call(anonymous_client, method, fill(path), org_admin)

    assert response.status_code == 403, response.text


# --- API tokens ----------------------------------------------------------------


def make_token(db: Session, scope: str) -> ApiToken:
    token = ApiToken(
        id=uuid.uuid4(),
        organization_id=TEST_ORGANIZATION_ID,
        name="ERP",
        scope=scope,
        client_id=f"api-token-{uuid.uuid4()}",
        keycloak_client_uuid="kc-1",
        created_by_id="admin-1",
        created_by_name="Anna Admin",
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db.add(token)
    db.commit()
    return token


@pytest.mark.parametrize(
    ("method", "path"),
    [e for e in PRIVATE if org_admin_only(*e) or PLATFORM_ONLY.search(e[1])],
)
def test_api_tokens_never_reach_admin_pages(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch, method, path
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "0")
    token = make_token(db, "checker")

    response = call(
        anonymous_client, method, fill(path), api_token_header(tokens, str(token.id))
    )

    assert response.status_code == 403, response.text


@pytest.mark.parametrize(
    ("method", "path"), [e for e in PRIVATE if e[0] in WRITE_METHODS]
)
def test_reviewer_api_tokens_cannot_change_anything(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch, method, path
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "0")
    token = make_token(db, "reviewer")
    headers = api_token_header(tokens, str(token.id), role="reviewer")

    response = call(anonymous_client, method, fill(path), headers)

    assert response.status_code == 403, response.text


# --- Organisations never see each other's data ---------------------------------


@pytest.fixture
def data_of_organisation_a(client: TestClient, db: Session) -> dict[str, str]:
    """A partner with a finished check and a note, and an API token, all of the test
    organisation (organisation A)."""
    started = client.post(
        "/api/v1/checks", json={"vat_number": VAT, "company_name": "Secret A GmbH"}
    )
    assert started.status_code == 202, started.text
    run_id = started.json()["check_id"]
    note = client.post(f"/api/v1/runs/{run_id}/notes", json={"text": "only for A"})
    assert note.status_code in (200, 201), note.text
    token = make_token(db, "checker")
    return {
        "partner_id": started.json()["partner_id"],
        "run_id": run_id,
        "check_id": run_id,
        "token_id": str(token.id),
    }


@pytest.fixture
def organisation_b(anonymous_client: TestClient, tokens, db: Session) -> dict:
    """Admin of another organisation, with every role an organisation can give."""
    other = Organization(id=uuid.uuid4(), name="Other GmbH")
    db.add(other)
    db.commit()
    token = tokens.make(
        sub="other-admin",
        email="admin@other.example",
        extra={
            "organization_id": str(other.id),
            "realm_access": {"roles": ["org-admin", "checker"]},
        },
    )
    return bearer(token)


OWN_DATA = [
    e for e in PRIVATE if re.search(r"\{(partner_id|run_id|check_id|token_id)\}", e[1])
]


def test_every_endpoint_with_an_id_is_checked() -> None:
    # Partners, runs, evidence, notes, PDF, the Check API and API tokens.
    assert len(OWN_DATA) >= 18


@pytest.mark.parametrize(("method", "path"), OWN_DATA)
def test_another_organisation_cannot_reach_our_data(
    anonymous_client: TestClient,
    data_of_organisation_a: dict[str, str],
    organisation_b: dict[str, str],
    method: str,
    path: str,
) -> None:
    response = call(
        anonymous_client, method, fill(path, data_of_organisation_a), organisation_b
    )

    # Not found, as if it did not exist: the other organisation learns nothing.
    assert response.status_code == 404, response.text
    assert "Secret A GmbH" not in response.text
    assert "only for A" not in response.text


def test_another_organisation_sees_none_of_our_data_in_lists(
    anonymous_client: TestClient,
    data_of_organisation_a: dict[str, str],
    organisation_b: dict[str, str],
) -> None:
    for path in (
        "/api/v1/partners",
        "/api/v1/partners/archived",
        "/api/v1/history",
        "/api/v1/history/users",
        "/api/v1/api-tokens",
        "/api/v1/security-events",
        "/api/v1/organization",
        "/api/v1/organization/export",
    ):
        response = anonymous_client.get(path, headers=organisation_b)

        assert response.status_code == 200, (path, response.text)
        content = response.content
        assert b"Secret A GmbH" not in content, path
        assert data_of_organisation_a["partner_id"].encode() not in content, path
        assert data_of_organisation_a["run_id"].encode() not in content, path
        assert data_of_organisation_a["token_id"].encode() not in content, path


def test_a_check_of_another_organisation_cannot_be_started_by_its_numbers(
    anonymous_client: TestClient,
    data_of_organisation_a: dict[str, str],
    organisation_b: dict[str, str],
) -> None:
    # Same VAT number in organisation B: B gets its own partner, never A's.
    response = anonymous_client.post(
        "/api/v1/checks", json={"vat_number": VAT}, headers=organisation_b
    )

    assert response.status_code == 202, response.text
    assert response.json()["partner_id"] != data_of_organisation_a["partner_id"]
    assert response.json()["partner_created"] is True


_OTHER_KEY = None


def _other_key():
    """A signing key that is not the identity provider's (made once, it is slow)."""
    global _OTHER_KEY
    if _OTHER_KEY is None:
        from cryptography.hazmat.primitives.asymmetric import rsa

        _OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return _OTHER_KEY


def test_the_same_ids_work_for_their_own_organisation(
    client: TestClient, data_of_organisation_a: dict[str, str]
) -> None:
    # Control for the test above: the 404 there comes from the organisation, not from
    # wrong ids.
    for method, path in OWN_DATA:
        if method != "GET" or "token_id" in path:
            continue
        response = client.get(fill(path, data_of_organisation_a))

        assert response.status_code == 200, (path, response.text)
