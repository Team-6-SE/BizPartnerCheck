"""SCRUM-50: platform administration of customer organisations.

Only verified platform-admin tokens can call these endpoints. The tenant checks
always use the database, not a possibly stale role or status in a JWT.
"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.auth import PlatformAdmin
from app.db.models import (
    ApiIdempotencyKey,
    ApiToken,
    CheckNote,
    CheckResult,
    CheckRun,
    EvidenceRecord,
    Organization,
    Partner,
    SecurityEvent,
)
from app.db.session import get_db
from app.errors import api_error
from app.security.events import EventType, record_event
from app.users.directory import KeycloakDirectory, get_directory

router = APIRouter(prefix="/admin/organizations", tags=["platform administration"])
DbSession = Annotated[Session, Depends(get_db)]
Directory = Annotated[KeycloakDirectory, Depends(get_directory)]


class OrganizationSummary(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    status: str
    user_count: int
    check_count: int


class StatusUpdate(BaseModel):
    suspended: bool


def _get_organization(db: Session, organization_id: uuid.UUID) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise api_error(404, "organization_not_found", "Organization not found.")
    return organization


def _summary(db: Session, org: Organization, user_count: int) -> OrganizationSummary:
    # Keycloak is the source of truth for users, Postgres for checks.
    return OrganizationSummary(
        id=org.id,
        name=org.name,
        created_at=org.created_at,
        status=org.status,
        user_count=user_count,
        check_count=db.scalar(
            select(func.count(CheckRun.id)).where(CheckRun.organization_id == org.id)
        )
        or 0,
    )


@router.get("", response_model=list[OrganizationSummary])
def list_organizations(
    _admin: PlatformAdmin, db: DbSession, directory: Directory
) -> list[OrganizationSummary]:
    orgs = db.scalars(
        select(Organization).order_by(Organization.created_at, Organization.id)
    ).all()
    user_counts = directory.user_counts_by_organization({org.id for org in orgs})
    return [_summary(db, org, user_counts[org.id]) for org in orgs]


@router.patch("/{organization_id}/status", response_model=OrganizationSummary)
def change_organization_status(
    organization_id: uuid.UUID,
    body: StatusUpdate,
    _admin: PlatformAdmin,
    db: DbSession,
    directory: Directory,
) -> OrganizationSummary:
    org = _get_organization(db, organization_id)
    new_status = "suspended" if body.suspended else "active"
    if org.status != new_status:
        action = "suspended" if body.suspended else "reactivated"
        event_type = (
            EventType.ORGANIZATION_SUSPENDED
            if body.suspended
            else EventType.ORGANIZATION_REACTIVATED
        )
        record_event(
            db,
            organization_id=None,
            event_type=event_type,
            actor=_admin,
            summary=f"Organization {org.name} {action}.",
            subject_id=str(org.id),
            details={"organization_id": str(org.id), "organization_name": org.name},
        )
        org.status = new_status
    db.commit()
    db.refresh(org)
    return _summary(db, org, len(directory.list_users(org.id)))


class DeleteConfirmation(BaseModel):
    confirm_name: str


@router.post("/{organization_id}/delete")
def delete_organization(
    organization_id: uuid.UUID,
    body: DeleteConfirmation,
    _admin: PlatformAdmin,
    db: DbSession,
    directory: Directory,
) -> dict[str, str]:
    # Fail closed: delete only suspended organisations with no Keycloak members.
    # This avoids orphaning user accounts in the identity provider.
    org = db.scalar(
        select(Organization).where(Organization.id == organization_id).with_for_update()
    )
    if org is None:
        raise api_error(404, "organization_not_found", "Organization not found.")
    if body.confirm_name != org.name:
        raise api_error(
            422,
            "delete_confirmation_mismatch",
            "Type the exact organization name to confirm.",
        )
    if org.status != "suspended":
        raise api_error(409, "organization_not_suspended", "Suspend before deletion.")
    if directory.list_users(organization_id):
        raise api_error(
            409, "organization_has_users", "Remove or transfer users before deletion."
        )
    # API tokens are Keycloak clients too: revoking them removes the clients.
    if db.scalar(
        select(func.count(ApiToken.id)).where(
            ApiToken.organization_id == organization_id,
            ApiToken.revoked_at.is_(None),
        )
    ):
        raise api_error(
            409,
            "organization_has_api_tokens",
            "Revoke the organisation's API tokens before deletion.",
        )
    if db.scalar(
        select(func.count(CheckRun.id)).where(
            CheckRun.organization_id == organization_id,
            CheckRun.status == "running",
        )
    ):
        raise api_error(
            409,
            "organization_has_running_checks",
            "Wait until all checks have finished.",
        )
    partner_ids = select(Partner.id).where(Partner.organization_id == organization_id)
    run_ids = select(CheckRun.id).where(CheckRun.organization_id == organization_id)
    db.execute(
        delete(CheckResult).where(
            (CheckResult.partner_id.in_(partner_ids))
            | (CheckResult.run_id.in_(run_ids))
        )
    )
    db.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'on'"))
    db.execute(
        delete(EvidenceRecord).where(EvidenceRecord.organization_id == organization_id)
    )
    db.execute(
        delete(ApiIdempotencyKey).where(
            ApiIdempotencyKey.organization_id == organization_id
        )
    )
    # Notes (S6.4) point to the runs, so they go before the runs.
    db.execute(delete(CheckNote).where(CheckNote.organization_id == organization_id))
    db.execute(delete(CheckRun).where(CheckRun.organization_id == organization_id))
    db.execute(delete(Partner).where(Partner.organization_id == organization_id))
    db.execute(delete(ApiToken).where(ApiToken.organization_id == organization_id))
    record_event(
        db,
        organization_id=None,
        event_type=EventType.ORGANIZATION_DELETED,
        actor=_admin,
        summary=f"Organization {org.name} deleted.",
        subject_id=str(org.id),
        details={"organization_id": str(org.id), "organization_name": org.name},
    )
    # Required by append-only trigger; transaction local, not global.
    db.execute(text("SET LOCAL bizpartnercheck.allow_security_event_delete = 'on'"))
    db.execute(
        delete(SecurityEvent).where(SecurityEvent.organization_id == organization_id)
    )
    db.delete(org)
    db.commit()
    return {"message": "Organization deleted."}
