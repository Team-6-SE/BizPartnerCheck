"""The signed-in user's own organisation: name and its own VAT number (SCRUM-40).

GET  /api/v1/organization          name, VAT number and retention period, for everyone
PUT  /api/v1/organization          change the VAT number, organisation admins only
GET  /api/v1/organization/export   all checks as ZIP (JSON, CSV, PDFs), admins only (S6.5)
POST /api/v1/organization/delete   delete the organisation with all its data, admins
                                   only, after typing its name (S6.5)

The organisation's VAT number is sent to VIES as the requester with every VAT
check. VIES then answers with a consultation number: proof that the check was
made. A wrong number makes VIES refuse every check (INVALID_REQUESTER_INFO), so
the format is checked before it is saved. Details: docs/vies.md
"""

import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_tokens.keycloak import TokenClients
from app.auth import OrgAdmin
from app.db.models import ApiToken, Organization
from app.db.session import get_db
from app.errors import api_error
from app.organization.data import (
    delete_organization_data,
    has_running_checks,
    retention_years,
)
from app.organization.export import build_export
from app.partners.vat import InvalidVatNumber, validate_vat_number
from app.reports.pdf import Language
from app.security.events import EventType, record_event
from app.tenancy import get_current_organization_id
from app.users.directory import Directory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/organization", tags=["organization"])

DbSession = Annotated[Session, Depends(get_db)]
OrganizationId = Annotated[uuid.UUID, Depends(get_current_organization_id)]


class OrganizationRead(BaseModel):
    id: uuid.UUID
    name: str
    # Stored normalised (e.g. "ATU12345678"); null until an admin sets it.
    vat_number: str | None
    # Checks older than this are deleted automatically (S6.5, EVIDENCE_RETENTION_YEARS).
    retention_years: int


class OrganizationUpdate(BaseModel):
    # Empty or null removes the number: VIES is then asked without a requester and
    # gives no consultation number.
    vat_number: str | None = None


def _organization(db: Session, organization_id: uuid.UUID) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise api_error(
            status.HTTP_404_NOT_FOUND,
            "organization_not_found",
            "Your organisation does not exist.",
        )
    return organization


def _read(organization: Organization) -> OrganizationRead:
    return OrganizationRead(
        id=organization.id,
        name=organization.name,
        vat_number=organization.vat_number,
        retention_years=retention_years(),
    )


@router.get("", response_model=OrganizationRead)
def get_organization(
    db: DbSession, organization_id: OrganizationId
) -> OrganizationRead:
    """The organisation of the signed-in user."""
    return _read(_organization(db, organization_id))


@router.put(
    "",
    response_model=OrganizationRead,
    responses={
        403: {"description": "Not an organisation admin"},
        409: {"description": "Another organisation already uses this VAT number"},
        422: {"description": "The VAT number does not have a valid format"},
    },
)
def update_organization(
    body: OrganizationUpdate,
    _admin: OrgAdmin,
    db: DbSession,
    organization_id: OrganizationId,
) -> OrganizationRead:
    """Set or remove the organisation's own VAT number (the VIES requester)."""
    vat_number = None
    if body.vat_number is not None and body.vat_number.strip():
        try:
            vat_number = validate_vat_number(body.vat_number)
        except InvalidVatNumber as exc:
            raise api_error(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "invalid_vat_format",
                str(exc),
                field="vat_number",
            ) from exc

    if vat_number is not None:
        taken = db.scalar(
            select(Organization.id).where(
                Organization.vat_number == vat_number,
                Organization.id != organization_id,
            )
        )
        if taken is not None:
            raise api_error(
                status.HTTP_409_CONFLICT,
                "organization_vat_taken",
                "Another organisation already uses this VAT number.",
                field="vat_number",
            )

    organization = _organization(db, organization_id)
    organization.vat_number = vat_number
    db.commit()
    db.refresh(organization)
    return _read(organization)


@router.get("/export", response_class=Response)
def export_checks(
    admin: OrgAdmin,
    request: Request,
    db: DbSession,
    organization_id: OrganizationId,
    lang: Annotated[Language, Query()] = "en",
) -> Response:
    """All checks of the organisation as ZIP: checks.json, checks.csv and a PDF per check."""
    organization = _organization(db, organization_id)
    data, count = build_export(db, organization, lang)
    # Exports are security events (who took which data out, and when).
    record_event(
        db,
        organization_id=organization_id,
        event_type=EventType.DATA_EXPORTED,
        actor=admin,
        summary=f"All checks exported ({count} {'check' if count == 1 else 'checks'}, {lang})",
        ip_address=request.client.host if request.client else None,
        details={"export": "all_checks", "checks": count, "language": lang},
    )
    db.commit()
    filename = f"bizpartnercheck-export-{datetime.now(UTC):%Y-%m-%d}.zip"
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


class DeleteConfirmation(BaseModel):
    # The organisation's exact name, typed by the admin.
    confirm_name: str


class DeletedRead(BaseModel):
    message: str
    deleted: dict[str, int]
    users_removed: int
    # Sign-in accounts Keycloak could not remove (a platform admin removes them).
    users_not_removed: int


@router.post(
    "/delete",
    response_model=DeletedRead,
    responses={
        403: {"description": "Not an organisation admin"},
        409: {"description": "Checks are still running"},
        422: {"description": "The typed name does not match"},
    },
)
def delete_organization(
    body: DeleteConfirmation,
    admin: OrgAdmin,
    request: Request,
    db: DbSession,
    organization_id: OrganizationId,
    directory: Directory,
    keycloak: TokenClients,
) -> DeletedRead:
    """Delete the organisation with all its data, its users' accounts and API tokens.

    Cannot be undone. Export the checks first (GET /organization/export).
    """
    organization = db.scalar(
        select(Organization).where(Organization.id == organization_id).with_for_update()
    )
    if organization is None:
        raise api_error(
            status.HTTP_404_NOT_FOUND,
            "organization_not_found",
            "Your organisation does not exist.",
        )
    if body.confirm_name.strip() != organization.name:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "delete_confirmation_mismatch",
            "Type the exact organisation name to confirm.",
            field="confirm_name",
        )
    if has_running_checks(db, organization_id):
        raise api_error(
            status.HTTP_409_CONFLICT,
            "organization_has_running_checks",
            "Wait until all checks have finished.",
        )
    # Read from Keycloak first: if it is not reachable, nothing is deleted.
    users = directory.list_users(organization_id)
    client_uuids = list(
        db.scalars(
            select(ApiToken.keycloak_client_uuid).where(
                ApiToken.organization_id == organization_id
            )
        )
    )

    name = organization.name
    counts = delete_organization_data(db, organization_id)
    # Not tied to the organisation (its log is deleted with it), so the deletion itself
    # stays on record for the platform.
    record_event(
        db,
        organization_id=None,
        event_type=EventType.ORGANIZATION_DELETED,
        actor=admin,
        summary=f"Organization {name} deleted by its admin.",
        subject_id=str(organization_id),
        ip_address=request.client.host if request.client else None,
        details={
            "organization_id": str(organization_id),
            "organization_name": name,
            "deleted": counts,
            "users": len(users),
        },
    )
    db.delete(organization)
    db.commit()

    # After the data is gone: remove the sign-in accounts and the API token clients.
    # A failure here leaves no data behind; the platform admin removes what is left.
    for client_uuid in client_uuids:
        keycloak.delete_quietly(client_uuid)
    removed = 0
    for user in users:
        try:
            directory.delete(user["id"])
            removed += 1
        except Exception:  # noqa: BLE001
            logger.exception(
                "Could not remove user %s of deleted organisation", user.get("id")
            )
    return DeletedRead(
        message="Organization deleted.",
        deleted=counts,
        users_removed=removed,
        users_not_removed=len(users) - removed,
    )
