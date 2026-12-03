"""API tokens for ERP software (SCRUM-57, S7.1). See docs/api-tokens.md."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_tokens.keycloak import CreatedClient, get_token_clients
from app.db.models import ApiToken, Organization, SecurityEvent
from app.errors import api_error
from app.main import app
from app.tenancy import TEST_ORGANIZATION_ID


class FakeTokenClients:
    """Stands in for Keycloak: remembers the clients it was asked to create or delete."""

    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.deleted: list[str] = []
        self.fail = False

    def create(self, **kwargs: Any) -> CreatedClient:
        if self.fail:
            raise api_error(503, "token_service_unavailable", "Keycloak is down.")
        self.created.append(kwargs)
        return CreatedClient(
            keycloak_uuid=f"kc-{len(self.created)}",
            secret=f"secret-{len(self.created)}",
        )

    def delete(self, keycloak_uuid: str) -> None:
        self.deleted.append(keycloak_uuid)

    def delete_quietly(self, keycloak_uuid: str) -> None:
        self.delete(keycloak_uuid)


@pytest.fixture
def keycloak(anonymous_client: TestClient) -> Iterator[FakeTokenClients]:
    fake = FakeTokenClients()
    app.dependency_overrides[get_token_clients] = lambda: fake
    yield fake


@pytest.fixture
def admin(anonymous_client: TestClient, admin_token: str) -> TestClient:
    anonymous_client.headers["Authorization"] = f"Bearer {admin_token}"
    return anonymous_client


def create(client: TestClient, **body: Any) -> Any:
    payload = {"name": "SAP", "scope": "checker", **body}
    return client.post("/api/v1/api-tokens", json=payload)


def api_token_header(
    tokens,
    token_id: str,
    role: str = "checker",
    audience: str = "account",
    **extra: Any,
) -> dict:
    """An access token as Keycloak issues it to the client of an API token.

    Keycloak names the client in "azp"; the token has no audience for this API and no
    organisation (the API may not add mappers to the clients it creates).
    """
    jwt = tokens.make(
        sub="service-account-1",
        email=None,
        name=None,
        audience=audience,
        omit=("organization_id",),
        extra={
            "azp": f"api-token-{token_id}",
            "realm_access": {"roles": [role, "default-roles-bizpartnercheck"]},
            **extra,
        },
    )
    return {"Authorization": f"Bearer {jwt}"}


# --- Create -------------------------------------------------------------------


def test_admin_creates_token_and_sees_the_secret_once(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    response = create(admin, name="  SAP Business One  ", expires_in_days=30)

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["name"] == "SAP Business One"
    assert body["scope"] == "checker"
    assert body["status"] == "active"
    assert body["client_secret"] == "secret-1"
    assert body["client_id"] == f"api-token-{body['id']}"
    assert body["token_url"].endswith("/protocol/openid-connect/token")
    assert body["created_by"] == "Anna Admin"
    expires = datetime.fromisoformat(body["expires_at"])
    assert timedelta(days=29) < expires - datetime.now(UTC) <= timedelta(days=30)

    # Keycloak got the organisation, the token ID and the role for the client.
    (call,) = keycloak.created
    assert call["organization_id"] == TEST_ORGANIZATION_ID
    assert str(call["token_id"]) == body["id"]
    assert call["role"] == "checker"

    # The secret is not stored and not shown in the list.
    stored = db.get(ApiToken, uuid.UUID(body["id"]))
    assert stored is not None
    assert "secret-1" not in str(vars(stored))
    listed = admin.get("/api/v1/api-tokens").json()
    assert "client_secret" not in listed[0]


def test_creating_a_token_is_in_the_security_log(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    body = create(admin, scope="reviewer").json()

    event = db.scalar(
        select(SecurityEvent).where(SecurityEvent.event_type == "API_TOKEN_CREATED")
    )
    assert event is not None
    assert event.actor_id == "admin-1"
    assert event.subject_id == body["client_id"]
    assert event.details["scope"] == "reviewer"
    assert "secret" not in str(event.details)


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   "},
        {"name": ""},
        {"scope": "org-admin"},
        {"expires_in_days": 0},
        {"expires_in_days": 366},
    ],
)
def test_invalid_input_is_refused(
    admin: TestClient, keycloak: FakeTokenClients, payload: dict
) -> None:
    response = create(admin, **payload)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert keycloak.created == []


def test_keycloak_down_creates_nothing(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    keycloak.fail = True

    response = create(admin)

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert db.scalars(select(ApiToken)).all() == []


def test_number_of_active_tokens_is_limited(
    admin: TestClient, keycloak: FakeTokenClients, monkeypatch
) -> None:
    monkeypatch.setattr("app.api_tokens.router.MAX_ACTIVE_TOKENS", 2)
    create(admin)
    first = create(admin).json()

    assert create(admin).status_code == status.HTTP_409_CONFLICT
    # A revoked token no longer counts.
    admin.post(f"/api/v1/api-tokens/{first['id']}/revoke")
    assert create(admin).status_code == status.HTTP_201_CREATED


# --- Only organisation admins ---------------------------------------------------


def test_only_org_admins_manage_tokens(
    client: TestClient, keycloak: FakeTokenClients
) -> None:
    # `client` is a checker.
    assert client.get("/api/v1/api-tokens").status_code == status.HTTP_403_FORBIDDEN
    assert create(client).status_code == status.HTTP_403_FORBIDDEN
    revoke = client.post(f"/api/v1/api-tokens/{uuid.uuid4()}/revoke")
    assert revoke.status_code == status.HTTP_403_FORBIDDEN
    assert keycloak.created == []


def test_an_api_token_cannot_manage_tokens(
    admin: TestClient, keycloak: FakeTokenClients, tokens
) -> None:
    token = create(admin).json()

    response = admin.get(
        "/api/v1/api-tokens", headers=api_token_header(tokens, token["id"])
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


# --- List ---------------------------------------------------------------------


def test_list_shows_details_and_only_own_organisation(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    other = Organization(name="Other GmbH")
    db.add(other)
    db.flush()
    db.add(
        ApiToken(
            organization_id=other.id,
            name="Not ours",
            scope="checker",
            client_id="api-token-other",
            keycloak_client_uuid="kc-other",
            created_by_id="someone",
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    db.flush()
    create(admin, name="First")
    create(admin, name="Second", scope="reviewer")

    listed = admin.get("/api/v1/api-tokens").json()

    assert [t["name"] for t in listed] == ["Second", "First"]
    assert set(listed[0]) >= {
        "name",
        "scope",
        "created_by",
        "created_at",
        "expires_at",
        "last_used_at",
        "status",
    }
    assert listed[0]["last_used_at"] is None


def test_expired_token_is_listed_as_expired(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    token = create(admin).json()
    stored = db.get(ApiToken, uuid.UUID(token["id"]))
    stored.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.flush()

    assert admin.get("/api/v1/api-tokens").json()[0]["status"] == "expired"


# --- Using a token --------------------------------------------------------------


def test_checker_token_can_read_and_write(
    admin: TestClient, keycloak: FakeTokenClients, tokens, db: Session
) -> None:
    token = create(admin, scope="checker").json()
    headers = api_token_header(tokens, token["id"], role="checker")

    assert admin.get("/api/v1/partners", headers=headers).status_code == 200
    added = admin.post(
        "/api/v1/partners", json={"vat_number": "ATU12345678"}, headers=headers
    )
    assert added.status_code == status.HTTP_201_CREATED
    # Last use is recorded.
    assert db.get(ApiToken, uuid.UUID(token["id"])).last_used_at is not None


def test_reviewer_token_is_read_only(
    admin: TestClient, keycloak: FakeTokenClients, tokens
) -> None:
    token = create(admin, scope="reviewer").json()
    headers = api_token_header(tokens, token["id"], role="reviewer")

    assert admin.get("/api/v1/partners", headers=headers).status_code == 200
    added = admin.post(
        "/api/v1/partners", json={"vat_number": "ATU12345678"}, headers=headers
    )
    assert added.status_code == status.HTTP_403_FORBIDDEN


def test_unknown_token_is_refused(anonymous_client: TestClient, tokens) -> None:
    response = anonymous_client.get(
        "/api/v1/partners", headers=api_token_header(tokens, str(uuid.uuid4()))
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "token_revoked"


def test_organisation_comes_from_the_token_record(
    admin: TestClient, keycloak: FakeTokenClients, tokens
) -> None:
    admin.post("/api/v1/partners", json={"vat_number": "ATU12345678"})
    token = create(admin).json()
    # Even a forged organisation claim is ignored: the token record decides.
    headers = api_token_header(
        tokens, token["id"], organization_id="00000000-0000-0000-0000-000000000099"
    )

    response = admin.get("/api/v1/partners", headers=headers)

    assert response.status_code == 200
    assert [p["vat_number"] for p in response.json()["items"]] == ["ATU12345678"]


def test_token_addressed_to_the_api_is_still_checked(
    anonymous_client: TestClient, tokens
) -> None:
    headers = api_token_header(
        tokens, str(uuid.uuid4()), audience="bizpartnercheck-api"
    )

    response = anonymous_client.get("/api/v1/partners", headers=headers)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "token_revoked"


def test_other_clients_without_our_audience_are_refused(
    anonymous_client: TestClient, tokens
) -> None:
    jwt = tokens.make(audience="account", extra={"azp": "some-other-client"})

    response = anonymous_client.get(
        "/api/v1/partners", headers={"Authorization": f"Bearer {jwt}"}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "invalid_token"


def test_client_id_must_hold_a_valid_token_id(
    anonymous_client: TestClient, tokens
) -> None:
    jwt = tokens.make(audience="account", extra={"azp": "api-token-not-a-uuid"})

    response = anonymous_client.get(
        "/api/v1/partners", headers={"Authorization": f"Bearer {jwt}"}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "invalid_token"


def test_expired_token_is_refused(
    admin: TestClient, keycloak: FakeTokenClients, tokens, db: Session
) -> None:
    token = create(admin).json()
    db.get(ApiToken, uuid.UUID(token["id"])).expires_at = datetime.now(UTC) - timedelta(
        seconds=1
    )
    db.flush()

    response = admin.get(
        "/api/v1/partners", headers=api_token_header(tokens, token["id"])
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "token_expired"


# --- Revoke ---------------------------------------------------------------------


def test_revoked_token_is_refused_immediately(
    admin: TestClient, keycloak: FakeTokenClients, tokens, db: Session
) -> None:
    token = create(admin).json()
    headers = api_token_header(tokens, token["id"])
    assert admin.get("/api/v1/partners", headers=headers).status_code == 200

    revoked = admin.post(f"/api/v1/api-tokens/{token['id']}/revoke")

    assert revoked.status_code == status.HTTP_200_OK
    assert revoked.json()["status"] == "revoked"
    # The access token Keycloak issued before is still signed and not expired,
    # but the API refuses it at once.
    response = admin.get("/api/v1/partners", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"]["code"] == "token_revoked"
    assert keycloak.deleted == ["kc-1"]
    event = db.scalar(
        select(SecurityEvent).where(SecurityEvent.event_type == "API_TOKEN_REVOKED")
    )
    assert event is not None
    assert event.actor_id == "admin-1"


def test_revoking_twice_logs_once(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    token = create(admin).json()

    admin.post(f"/api/v1/api-tokens/{token['id']}/revoke")
    again = admin.post(f"/api/v1/api-tokens/{token['id']}/revoke")

    assert again.status_code == status.HTTP_200_OK
    events = db.scalars(
        select(SecurityEvent).where(SecurityEvent.event_type == "API_TOKEN_REVOKED")
    ).all()
    assert len(events) == 1


def test_cannot_revoke_a_token_of_another_organisation(
    admin: TestClient, keycloak: FakeTokenClients, db: Session
) -> None:
    other = Organization(name="Other GmbH")
    db.add(other)
    db.flush()
    foreign = ApiToken(
        organization_id=other.id,
        name="Not ours",
        scope="checker",
        client_id="api-token-foreign",
        keycloak_client_uuid="kc-foreign",
        created_by_id="someone",
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    db.add(foreign)
    db.flush()

    response = admin.post(f"/api/v1/api-tokens/{foreign.id}/revoke")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert foreign.revoked_at is None
    assert keycloak.deleted == []


# --- Deleting the organisation (SCRUM-50) -----------------------------------------


def test_organisation_with_active_tokens_cannot_be_deleted(
    admin: TestClient, keycloak: FakeTokenClients, tokens, db: Session
) -> None:
    from app.users.directory import get_directory

    class NoUsers:
        def list_users(self, _organization_id: uuid.UUID) -> list:
            return []

    app.dependency_overrides[get_directory] = lambda: NoUsers()
    token = create(admin).json()
    db.get(Organization, TEST_ORGANIZATION_ID).status = "suspended"
    db.flush()
    platform = {
        "Authorization": "Bearer "
        + tokens.make(extra={"realm_access": {"roles": ["platform-admin"]}})
    }
    path = f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/delete"

    refused = admin.post(
        path, headers=platform, json={"confirm_name": "Test organization"}
    )
    assert refused.status_code == status.HTTP_409_CONFLICT
    assert refused.json()["detail"]["code"] == "organization_has_api_tokens"

    admin.post(f"/api/v1/api-tokens/{token['id']}/revoke")
    deleted = admin.post(
        path, headers=platform, json={"confirm_name": "Test organization"}
    )
    assert deleted.status_code == status.HTTP_200_OK
    assert db.scalars(select(ApiToken)).all() == []
