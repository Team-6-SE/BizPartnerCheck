"""SCRUM-50: platform administration and subscription enforcement."""

import uuid
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Organization
from app.main import app
from app.tenancy import TEST_ORGANIZATION_ID
from app.users.directory import get_directory


class FakeDirectory:
    def list_users(self, _organization_id: uuid.UUID) -> list[dict[str, Any]]:
        return []


def _auth(tokens: Any, roles: list[str]) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {tokens.make(extra={'realm_access': {'roles': roles}})}"
    }


def test_platform_list_requires_platform_role(
    anonymous_client: TestClient, tokens: Any
) -> None:
    response = anonymous_client.get(
        "/api/v1/admin/organizations", headers=_auth(tokens, ["org-admin"])
    )
    assert response.status_code == 403


def test_platform_can_list_and_change_subscription(
    anonymous_client: TestClient, tokens: Any, db: Session
) -> None:
    app.dependency_overrides[get_directory] = lambda: FakeDirectory()
    headers = _auth(tokens, ["platform-admin"])
    listed = anonymous_client.get("/api/v1/admin/organizations", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == str(TEST_ORGANIZATION_ID) for item in listed.json())

    response = anonymous_client.patch(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/status",
        json={"suspended": True},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "suspended"
    assert db.get(Organization, TEST_ORGANIZATION_ID).status == "suspended"

    # Customers retain read-only access to their organisation.
    customer = anonymous_client.get(
        "/api/v1/organization", headers=_auth(tokens, ["checker"])
    )
    assert customer.status_code == 200

    resumed = anonymous_client.patch(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/status",
        json={"suspended": False},
        headers=headers,
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "active"


def test_normal_customer_cannot_suspend(
    anonymous_client: TestClient, tokens: Any
) -> None:
    response = anonymous_client.patch(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/status",
        json={"suspended": True},
        headers=_auth(tokens, ["checker"]),
    )
    assert response.status_code == 403


def test_suspended_organization_cannot_start_checks(
    anonymous_client: TestClient, tokens: Any, db: Session
) -> None:
    organization = db.get(Organization, TEST_ORGANIZATION_ID)
    assert organization is not None
    organization.status = "suspended"
    db.flush()
    response = anonymous_client.post(
        f"/api/v1/partners/{uuid.uuid4()}/runs",
        headers=_auth(tokens, ["checker"]),
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "organization_suspended"


def test_deletion_requires_platform_admin(
    anonymous_client: TestClient, tokens: Any
) -> None:
    response = anonymous_client.post(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/delete",
        headers=_auth(tokens, ["checker"]),
        json={"confirm_name": "Test organization"},
    )
    assert response.status_code == 403


def test_delete_requires_suspension_and_matching_name(
    anonymous_client: TestClient, tokens: Any
) -> None:
    app.dependency_overrides[get_directory] = lambda: FakeDirectory()
    headers = _auth(tokens, ["platform-admin"])
    path = f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/delete"
    assert (
        anonymous_client.post(
            path, headers=headers, json={"confirm_name": "incorrect"}
        ).status_code
        == 422
    )
    response = anonymous_client.post(
        path, headers=headers, json={"confirm_name": "Test organization"}
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "organization_not_suspended"


def test_delete_rejects_remaining_users(
    anonymous_client: TestClient, tokens: Any, db: Session
) -> None:
    org = db.get(Organization, TEST_ORGANIZATION_ID)
    assert org is not None
    org.status = "suspended"
    db.flush()

    class HasUsers:
        def list_users(self, _org_id: uuid.UUID) -> list[dict[str, Any]]:
            return [{"id": str(uuid.uuid4())}]

    app.dependency_overrides[get_directory] = lambda: HasUsers()
    response = anonymous_client.post(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/delete",
        headers=_auth(tokens, ["platform-admin"]),
        json={"confirm_name": "Test organization"},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "organization_has_users"
