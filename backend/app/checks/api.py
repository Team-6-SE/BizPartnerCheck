"""Check API for ERP software (SCRUM-54, S7.2). See docs/check-api.md.

    POST /api/v1/checks          check a partner by id or by its numbers -> 202
    GET  /api/v1/checks/{id}     status and results of the check

An ERP system sends the numbers it knows. The partner is looked up in the
organisation by VAT number or company register number and created when it is new,
then all checks start at once, as with the "Check" button. Sending the same
Idempotency-Key again (after a timeout, say) gives the same check instead of a
second one. Works with an API token (docs/api-tokens.md) and with a signed-in user.
"""

import hashlib
import json
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Header, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser
from app.checks.router import (
    Adapters,
    DbSession,
    Dispatcher,
    OrganizationId,
    RunOptions,
    RunRead,
    Sessions,
    get_check_run,
    start_check_run,
    validated_trades,
)
from app.checks.licences import MAX_REQUIRED_TRADES
from app.db.models import ApiIdempotencyKey, Partner
from app.errors import api_error
from app.partners.router import PartnerCreate, _validated_identifiers, create_partner

router = APIRouter(prefix="/checks", tags=["check API"])

IDEMPOTENCY_KEY_MAX_LENGTH = 255


class CheckRequest(BaseModel):
    """Either the id of a known partner, or its VAT and/or company register number."""

    partner_id: uuid.UUID | None = None
    vat_number: str | None = None
    company_register_number: str | None = None
    # Used only when the partner is new.
    company_name: str | None = Field(default=None, max_length=255)
    # Trades the job needs (ids from GET /api/v1/trades), compared with GISA (S4.7).
    required_trades: list[str] = Field(default=[], max_length=MAX_REQUIRED_TRADES)


class CheckLinks(BaseModel):
    self: str
    partner: str
    history: str
    # Available once the check has finished.
    report_pdf: str


class CheckAccepted(BaseModel):
    check_id: uuid.UUID
    partner_id: uuid.UUID
    status: str
    # True when this request added the partner to the organisation.
    partner_created: bool
    links: CheckLinks
    run: RunRead


def _links(run: RunRead) -> CheckLinks:
    return CheckLinks(
        self=f"/api/v1/checks/{run.id}",
        partner=f"/api/v1/partners/{run.partner_id}",
        history=f"/api/v1/history?partner_id={run.partner_id}",
        report_pdf=f"/api/v1/runs/{run.id}/report.pdf",
    )


def _accepted(run: RunRead, partner_created: bool = False) -> CheckAccepted:
    return CheckAccepted(
        check_id=run.id,
        partner_id=run.partner_id,
        status=run.status,
        partner_created=partner_created,
        links=_links(run),
        run=run,
    )


def _request_hash(body: CheckRequest) -> str:
    data = body.model_dump(mode="json")
    # The same trades in another order (or twice) are the same request.
    trades = sorted(set(data["required_trades"]))
    if trades:
        data["required_trades"] = trades
    else:
        # Left out when empty, so keys stored before S4.7 still match their request.
        del data["required_trades"]
    canonical = json.dumps(data, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _stored_key(
    db: Session, organization_id: uuid.UUID, key: str
) -> ApiIdempotencyKey | None:
    return db.scalar(
        select(ApiIdempotencyKey).where(
            ApiIdempotencyKey.organization_id == organization_id,
            ApiIdempotencyKey.key == key,
        )
    )


def _replay(
    db: Session, organization_id: uuid.UUID, stored: ApiIdempotencyKey, hash_: str
) -> CheckAccepted:
    if stored.request_hash != hash_:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "idempotency_key_reused",
            "This Idempotency-Key was already used for a different request.",
        )
    return _accepted(get_check_run(stored.run_id, db, organization_id))


def _find_or_create_partner(
    db: Session, organization_id: uuid.UUID, body: CheckRequest
) -> tuple[uuid.UUID, bool]:
    """The partner to check and whether it was created now."""
    if body.partner_id is not None:
        if any((body.vat_number, body.company_register_number, body.company_name)):
            raise api_error(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "ambiguous_partner",
                "Send either partner_id or the partner's numbers, not both.",
                field="partner_id",
            )
        return body.partner_id, False

    numbers = PartnerCreate(
        vat_number=body.vat_number,
        company_register_number=body.company_register_number,
        company_name=body.company_name,
    )
    vat_number, register_number = _validated_identifiers(numbers)
    by_vat = (
        db.scalar(
            select(Partner).where(
                Partner.organization_id == organization_id,
                Partner.vat_number == vat_number,
            )
        )
        if vat_number
        else None
    )
    by_register = (
        db.scalar(
            select(Partner).where(
                Partner.organization_id == organization_id,
                Partner.company_register_number == register_number,
            )
        )
        if register_number
        else None
    )
    if by_vat and by_register and by_vat.id != by_register.id:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "partner_mismatch",
            "The VAT number and the company register number belong to two "
            "different partners.",
        )
    found = by_vat or by_register
    if found is not None:
        # The API never changes the numbers of a partner: the user adds a missing one
        # in the app on purpose. Until then the check is refused (SCRUM-248): without
        # that number whole sources would be left out, and the result could be green.
        other = register_number if found is by_vat else vat_number
        stored_other = (
            found.company_register_number if found is by_vat else found.vat_number
        )
        if other and stored_other and other != stored_other:
            raise api_error(
                status.HTTP_409_CONFLICT,
                "partner_mismatch",
                "The numbers sent do not match the stored partner.",
            )
        if other and not stored_other:
            register_missing = found is by_vat
            raise api_error(
                status.HTTP_409_CONFLICT,
                "partner_mismatch",
                "This partner is saved without a company register number. Add the "
                "number on the Partners page, then check again."
                if register_missing
                else "This partner is saved without a VAT number. Add the number on "
                "the Partners page, then check again.",
                field="company_register_number" if register_missing else "vat_number",
            )
        return found.id, False
    partner = create_partner(numbers, db, organization_id)
    return partner.id, True


@router.post(
    "",
    response_model=CheckAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def start_check(
    body: CheckRequest,
    response: Response,
    background: BackgroundTasks,
    db: DbSession,
    organization_id: OrganizationId,
    user: AuthenticatedUser,
    adapters: Adapters,
    sessions: Sessions,
    dispatch: Dispatcher,
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key",
            max_length=IDEMPOTENCY_KEY_MAX_LENGTH,
            description="Any unique string; a retry with the same key gives the "
            "same check.",
        ),
    ] = None,
) -> CheckAccepted:
    """Find or create the partner and start all its checks; returns at once (202).

    Poll GET /checks/{check_id} until the status is "complete" or "incomplete".
    """
    key = idempotency_key.strip() if idempotency_key else None
    # Before the partner is looked up: an unknown trade must not leave a new partner.
    validated_trades(body.required_trades)
    hash_ = _request_hash(body)
    if key:
        stored = _stored_key(db, organization_id, key)
        if stored is not None:
            response.status_code = status.HTTP_200_OK
            return _replay(db, organization_id, stored, hash_)

    partner_id, created = _find_or_create_partner(db, organization_id, body)
    run = start_check_run(
        partner_id,
        background,
        db,
        organization_id,
        user,
        adapters,
        sessions,
        dispatch,
        RunOptions(required_trades=body.required_trades),
    )
    if key:
        db.add(
            ApiIdempotencyKey(
                organization_id=organization_id,
                key=key,
                request_hash=hash_,
                run_id=run.id,
            )
        )
        try:
            db.commit()
        except IntegrityError:
            # The same key twice at the same moment: the first one wins. Its run and
            # ours are the same run, because a running run of a partner is reused.
            db.rollback()
            stored = _stored_key(db, organization_id, key)
            if stored is None:
                raise
            response.status_code = status.HTTP_200_OK
            return _replay(db, organization_id, stored, hash_)
    return _accepted(run, partner_created=created)


@router.get(
    "/{check_id}",
    response_model=CheckAccepted,
)
def get_check(
    check_id: uuid.UUID, db: DbSession, organization_id: OrganizationId
) -> CheckAccepted:
    """Status of the check and the results stored so far."""
    return _accepted(get_check_run(check_id, db, organization_id))
