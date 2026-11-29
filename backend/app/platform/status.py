"""Subscription enforcement for actions that initiate chargeable checks."""

import uuid
from sqlalchemy.orm import Session
from app.db.models import Organization
from app.errors import api_error


def require_active_organization(db: Session, organization_id: uuid.UUID) -> None:
    org = db.get(Organization, organization_id)
    if org is None:
        raise api_error(404, "organization_not_found", "Organization not found.")
    if org.status == "suspended":
        raise api_error(
            403,
            "organization_suspended",
            "This organization's subscription is suspended; checks cannot be started.",
        )
