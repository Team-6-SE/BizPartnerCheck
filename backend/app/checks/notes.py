"""Notes and decisions on a check run (S6.4).

    GET  /api/v1/runs/{run_id}/notes   the notes of a run, oldest first
    POST /api/v1/runs/{run_id}/notes   add a note (org admins and checkers)

A note documents the reasoning next to the evidence: a decision (APPROVED, REJECTED,
ON_HOLD, or none) and/or a text, with its author and time. Notes live in their own
table, so the evidence record and its hash never change. They are only added: the API
has no way to change or delete one. Reviewers can read them but not add them, like
everywhere in the app (require_business_role refuses their POST).
Details: docs/check-notes.md
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser
from app.checks.evidence import utc
from app.checks.runs import EMAIL_LENGTH, NAME_LENGTH, RUNNING
from app.db.models import CheckNote, CheckRun, Partner
from app.db.session import get_db
from app.errors import api_error
from app.security.events import EventType, record_event
from app.tenancy import get_current_organization_id

router = APIRouter(tags=["check notes"])

DbSession = Annotated[Session, Depends(get_db)]
OrganizationId = Annotated[uuid.UUID, Depends(get_current_organization_id)]

MAX_TEXT_LENGTH = 2000


class Decision(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ON_HOLD = "ON_HOLD"


class NoteCreate(BaseModel):
    decision: Decision | None = None
    text: str | None = Field(default=None, max_length=MAX_TEXT_LENGTH)


class NoteAuthor(BaseModel):
    type: str
    id: str
    name: str | None
    email: str | None


class NoteRead(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    decision: Decision | None
    text: str | None
    author: NoteAuthor
    created_at: datetime

    @classmethod
    def from_note(cls, note: CheckNote) -> "NoteRead":
        return cls(
            id=note.id,
            run_id=note.run_id,
            decision=Decision(note.decision) if note.decision else None,
            text=note.text,
            author=NoteAuthor(
                type=note.author_type,
                id=note.author_id,
                name=note.author_name,
                email=note.author_email,
            ),
            created_at=note.created_at,
        )


def _run(db: Session, run_id: uuid.UUID, organization_id: uuid.UUID) -> CheckRun:
    run = db.scalar(
        select(CheckRun).where(
            CheckRun.id == run_id, CheckRun.organization_id == organization_id
        )
    )
    if run is None:
        raise api_error(
            status.HTTP_404_NOT_FOUND, "run_not_found", "This check run does not exist."
        )
    return run


def notes_of(db: Session, run_id: uuid.UUID) -> list[CheckNote]:
    """The notes of a run, oldest first (also for the PDF report)."""
    return list(
        db.scalars(
            select(CheckNote)
            .where(CheckNote.run_id == run_id)
            .order_by(CheckNote.created_at, CheckNote.id)
        )
    )


def notes_for_report(db: Session, run_id: uuid.UUID) -> list[dict[str, Any]]:
    """The notes of a run as the PDF report and the export print them."""
    return [
        {
            "decision": note.decision,
            "text": note.text,
            "author": {
                "type": note.author_type,
                "id": note.author_id,
                "name": note.author_name,
                "email": note.author_email,
            },
            "created_at": utc(note.created_at),
        }
        for note in notes_of(db, run_id)
    ]


@router.get("/runs/{run_id}/notes", response_model=list[NoteRead])
def list_notes(
    run_id: uuid.UUID, db: DbSession, organization_id: OrganizationId
) -> list[NoteRead]:
    """The notes and decisions of a run, oldest first."""
    run = _run(db, run_id, organization_id)
    return [NoteRead.from_note(note) for note in notes_of(db, run.id)]


@router.post(
    "/runs/{run_id}/notes",
    response_model=NoteRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "The run is still running"}},
)
def add_note(
    run_id: uuid.UUID,
    body: NoteCreate,
    request: Request,
    db: DbSession,
    organization_id: OrganizationId,
    user: AuthenticatedUser,
) -> NoteRead:
    """Add a note or decision to a finished run. Notes cannot be changed later."""
    run = _run(db, run_id, organization_id)
    if run.status == RUNNING:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "run_running",
            "Notes can be added once the check has finished.",
        )
    text = (body.text or "").strip() or None
    if text is None and body.decision is None:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "empty_note",
            "Please write a note or choose a decision.",
            field="text",
        )
    api_token = user.api_token_id is not None
    note = CheckNote(
        organization_id=organization_id,
        run_id=run.id,
        decision=body.decision.value if body.decision else None,
        text=text,
        author_type="api_token" if api_token else "user",
        author_id=str(user.api_token_id) if api_token else user.id,
        author_name=(user.name or "")[:NAME_LENGTH] or None,
        author_email=(user.email or "")[:EMAIL_LENGTH] or None,
    )
    db.add(note)
    db.flush()  # gives the note its ID
    if note.decision:
        # A decision is a security event (who approved or rejected which partner);
        # in the same transaction as the note, like every app event.
        partner = db.get(Partner, run.partner_id)
        label = partner and (
            partner.company_name
            or partner.vat_number
            or partner.company_register_number
        )
        word = {"APPROVED": "Approved", "REJECTED": "Rejected", "ON_HOLD": "On hold"}
        record_event(
            db,
            organization_id=organization_id,
            event_type=EventType.CHECK_DECISION,
            actor=user,
            summary=f'Decision "{word[note.decision]}" added to a check of {label or "a partner"}',
            ip_address=request.client.host if request.client else None,
            details={
                "run_id": str(run.id),
                "note_id": str(note.id),
                "decision": note.decision,
            },
        )
    db.commit()
    db.refresh(note)
    return NoteRead.from_note(note)
