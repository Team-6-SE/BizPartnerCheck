"""API tokens for ERP and accounting software (SCRUM-57, S7.1).

Organisation admins create, list and revoke tokens:

    GET  /api/v1/api-tokens               all tokens of the organisation
    POST /api/v1/api-tokens               create one; the secret is in this answer only
    POST /api/v1/api-tokens/{id}/revoke   revoke one; it is refused at once

A token is a Keycloak client (client credentials). The software gets an access token
from Keycloak with the client ID and secret and calls the API with it, like the web
app. Details: docs/api-tokens.md
"""

import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api_tokens.keycloak import TokenClients
from app.auth import DEFAULT_ISSUER, OrgAdmin
from app.db.models import ApiToken
from app.db.session import get_db
from app.errors import api_error
from app.security.events import EventType, record_event
from app.tenancy import get_current_organization_id

router = APIRouter(prefix="/api-tokens", tags=["api tokens"])
OrganizationId = Annotated[uuid.UUID, Depends(get_current_organization_id)]
DbSession = Annotated[Session, Depends(get_db)]

# An organisation rarely needs more; a limit keeps a mistake from creating hundreds.
MAX_ACTIVE_TOKENS = 20
MAX_LIFETIME_DAYS = 365
DEFAULT_LIFETIME_DAYS = 90

Scope = Literal["checker", "reviewer"]


class CreateToken(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    scope: Scope = Field(
        description='"checker": start checks and read results; "reviewer": read only.'
    )
    expires_in_days: int = Field(
        default=DEFAULT_LIFETIME_DAYS, ge=1, le=MAX_LIFETIME_DAYS
    )

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Please enter a name.")
        return value


class TokenOut(BaseModel):
    id: uuid.UUID
    name: str
    scope: Scope
    client_id: str
    created_by: str | None
    created_at: datetime
    expires_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None
    status: Literal["active", "expired", "revoked"]


class CreatedTokenOut(TokenOut):
    # Shown once: the API keeps no copy and cannot show it again.
    client_secret: str
    token_url: str


def token_status(
    token: ApiToken, now: datetime
) -> Literal["active", "expired", "revoked"]:
    if token.revoked_at is not None:
        return "revoked"
    if token.expires_at <= now:
        return "expired"
    return "active"


def _present(token: ApiToken, now: datetime) -> dict[str, Any]:
    return {
        "id": token.id,
        "name": token.name,
        "scope": token.scope,
        "client_id": token.client_id,
        "created_by": token.created_by_name or token.created_by_email,
        "created_at": token.created_at,
        "expires_at": token.expires_at,
        "last_used_at": token.last_used_at,
        "revoked_at": token.revoked_at,
        "status": token_status(token, now),
    }


def token_url() -> str:
    """Where the software exchanges client ID and secret for an access token."""
    issuer = os.environ.get("OIDC_ISSUER") or DEFAULT_ISSUER
    return f"{issuer}/protocol/openid-connect/token"


@router.get("", response_model=list[TokenOut])
def list_tokens(
    admin: OrgAdmin, organization_id: OrganizationId, db: DbSession
) -> list[dict[str, Any]]:
    """All tokens of the organisation, newest first, including revoked and expired ones."""
    now = datetime.now(UTC)
    tokens = db.scalars(
        select(ApiToken)
        .where(ApiToken.organization_id == organization_id)
        .order_by(ApiToken.created_at.desc(), ApiToken.id)
    ).all()
    return [_present(token, now) for token in tokens]


@router.post("", response_model=CreatedTokenOut, status_code=status.HTTP_201_CREATED)
def create_token(
    body: CreateToken,
    admin: OrgAdmin,
    organization_id: OrganizationId,
    db: DbSession,
    keycloak: TokenClients,
) -> dict[str, Any]:
    """Create a token. The client secret is in this answer only and never shown again."""
    now = datetime.now(UTC)
    active = db.scalar(
        select(func.count())
        .select_from(ApiToken)
        .where(
            ApiToken.organization_id == organization_id,
            ApiToken.revoked_at.is_(None),
            ApiToken.expires_at > now,
        )
    )
    if (active or 0) >= MAX_ACTIVE_TOKENS:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "too_many_tokens",
            f"Your organisation already has {MAX_ACTIVE_TOKENS} active tokens. "
            "Please revoke one you no longer need first.",
        )

    token_id = uuid.uuid4()
    client_id = f"api-token-{token_id}"
    created = keycloak.create(
        client_id=client_id,
        name=body.name,
        organization_id=organization_id,
        token_id=token_id,
        role=body.scope,
    )
    token = ApiToken(
        id=token_id,
        organization_id=organization_id,
        name=body.name,
        scope=body.scope,
        client_id=client_id,
        keycloak_client_uuid=created.keycloak_uuid,
        created_by_id=admin.id,
        created_by_name=admin.name,
        created_by_email=admin.email,
        created_at=now,
        expires_at=now + timedelta(days=body.expires_in_days),
    )
    db.add(token)
    record_event(
        db,
        organization_id=organization_id,
        event_type=EventType.API_TOKEN_CREATED,
        actor=admin,
        summary=f'API token "{body.name}" created ({body.scope}).',
        subject_id=client_id,
        details={
            "token_id": str(token_id),
            "name": body.name,
            "scope": body.scope,
            "expires_at": token.expires_at.isoformat(),
        },
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        # Without the row the token would be refused anyway; do not leave the client behind.
        keycloak.delete_quietly(created.keycloak_uuid)
        raise
    return {
        **_present(token, now),
        "client_secret": created.secret,
        "token_url": token_url(),
    }


@router.post("/{token_id}/revoke", response_model=TokenOut)
def revoke_token(
    token_id: uuid.UUID,
    admin: OrgAdmin,
    organization_id: OrganizationId,
    db: DbSession,
    keycloak: TokenClients,
) -> dict[str, Any]:
    """Revoke a token. Requests with it are refused at once; revoking twice is harmless."""
    token = db.scalar(
        select(ApiToken)
        .where(ApiToken.id == token_id, ApiToken.organization_id == organization_id)
        .with_for_update()
    )
    if token is None:
        raise api_error(
            status.HTTP_404_NOT_FOUND, "token_not_found", "API token not found."
        )
    now = datetime.now(UTC)
    if token.revoked_at is None:
        # First refuse it here (takes effect at once, also for access tokens Keycloak
        # already issued), then remove the client so no new access tokens are issued.
        token.revoked_at = now
        token.revoked_by_id = admin.id
        token.revoked_by_email = admin.email
        record_event(
            db,
            organization_id=organization_id,
            event_type=EventType.API_TOKEN_REVOKED,
            actor=admin,
            summary=f'API token "{token.name}" revoked.',
            subject_id=token.client_id,
            details={"token_id": str(token.id), "name": token.name},
        )
        db.commit()
    # Also on a second call: removes a client a failed earlier call may have left. If
    # Keycloak is down, the token stays refused here; revoking again removes the client.
    keycloak.delete_quietly(token.keycloak_client_uuid)
    return _present(token, now)
