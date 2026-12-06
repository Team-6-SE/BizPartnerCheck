"""SCRUM-50: platform administration and subscription enforcement."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    CheckNote,
    CheckResult,
    CheckRun,
    EvidenceRecord,
    Organization,
    Partner,
    SecurityEvent,
)
from app.main import app
from app.tenancy import TEST_ORGANIZATION_ID
from app.users.directory import KeycloakDirectory, get_directory


class FakeDirectory:
    def list_users(self, _organization_id: uuid.UUID) -> list[dict[str, Any]]:
        return []

    def user_counts_by_organization(
        self, organization_ids: set[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        return dict.fromkeys(organization_ids, 0)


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


def test_user_counts_by_organization_uses_one_paged_directory_query(
    monkeypatch: Any,
) -> None:
    directory = KeycloakDirectory()
    organizations = {uuid.uuid4(), uuid.uuid4()}
    first, second = sorted(organizations, key=str)
    calls: list[tuple[str, str, dict[str, Any]]] = []
    pages = [
        [
            {"attributes": {"organization_id": [str(first)]}},
            *[{} for _ in range(199)],
        ],
        [
            {"attributes": {"organization_id": [str(second)]}},
            {"attributes": {"organization_id": [str(first)]}},
        ],
    ]

    def request(method: str, path: str, **kwargs: Any) -> Any:
        calls.append((method, path, kwargs))
        return SimpleNamespace(json=lambda: pages.pop(0))

    monkeypatch.setattr(directory, "_request", request)
    try:
        assert directory.user_counts_by_organization(organizations) == {
            first: 2,
            second: 1,
        }
    finally:
        directory.close()

    assert len(calls) == 2
    assert [call[2]["params"]["first"] for call in calls] == [0, 200]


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
    events = list(
        db.scalars(
            select(SecurityEvent)
            .where(SecurityEvent.organization_id.is_(None))
            .order_by(SecurityEvent.occurred_at)
        )
    )
    assert [event.event_type for event in events] == [
        "ORGANIZATION_SUSPENDED",
        "ORGANIZATION_REACTIVATED",
    ]
    assert all(event.actor_id == "user-1" for event in events)
    assert all(
        event.details["organization_id"] == str(TEST_ORGANIZATION_ID)
        for event in events
    )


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


def test_delete_removes_evidence_and_keeps_platform_audit(
    anonymous_client: TestClient, tokens: Any, db: Session
) -> None:
    org = db.get(Organization, TEST_ORGANIZATION_ID)
    assert org is not None
    org.status = "suspended"
    partner = Partner(
        organization_id=org.id,
        vat_number="ATU12345675",
        is_archived=False,
    )
    db.add(partner)
    db.flush()
    now = datetime.now(UTC)
    run = CheckRun(
        organization_id=org.id,
        partner_id=partner.id,
        status="complete",
        sources=["VIES"],
        started_at=now,
        finished_at=now,
    )
    db.add(run)
    db.flush()
    result = CheckResult(
        partner_id=partner.id,
        run_id=run.id,
        source="VIES",
        status="OK",
        raw_response={"isValid": True},
        checked_at=now,
    )
    evidence = EvidenceRecord(
        organization_id=org.id,
        run_id=run.id,
        recorded_at=now,
        content="{}",
        hash_algorithm="sha256",
        content_hash="0" * 64,
    )
    note = CheckNote(
        organization_id=org.id,
        run_id=run.id,
        decision="APPROVED",
        text="Approved after the check.",
        author_type="user",
        author_id="user-1",
    )
    db.add_all([result, evidence, note])
    db.flush()
    app.dependency_overrides[get_directory] = lambda: FakeDirectory()

    response = anonymous_client.post(
        f"/api/v1/admin/organizations/{TEST_ORGANIZATION_ID}/delete",
        headers=_auth(tokens, ["platform-admin"]),
        json={"confirm_name": "Test organization"},
    )

    assert response.status_code == 200, response.text
    assert db.get(Organization, TEST_ORGANIZATION_ID) is None
    assert db.get(CheckRun, run.id) is None
    assert db.get(Partner, partner.id) is None
    assert db.get(CheckResult, result.id) is None
    assert db.get(EvidenceRecord, evidence.id) is None
    assert db.get(CheckNote, note.id) is None
    [event] = list(
        db.scalars(
            select(SecurityEvent).where(
                SecurityEvent.event_type == "ORGANIZATION_DELETED"
            )
        )
    )
    assert event.organization_id is None
    assert event.actor_id == "user-1"
    assert event.details == {
        "summary": "Organization Test organization deleted.",
        "organization_id": str(TEST_ORGANIZATION_ID),
        "organization_name": "Test organization",
    }
