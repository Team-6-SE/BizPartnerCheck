"""PDF proof report of a check run (S6.3).

    GET /api/v1/runs/{run_id}/report.pdf?lang=de|en

Made only from the stored evidence record (S6.1). Details: docs/pdf-report.md
"""

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser
from app.checks.evidence import compute_hash, utc
from app.checks.notes import notes_of
from app.checks.router import get_evidence_record
from app.db.session import get_db
from app.errors import api_error
from app.reports.pdf import Language, render_report
from app.security.events import EventType, record_event
from app.tenancy import get_current_organization_id

router = APIRouter(tags=["reports"])

DbSession = Annotated[Session, Depends(get_db)]
OrganizationId = Annotated[uuid.UUID, Depends(get_current_organization_id)]


@router.get("/runs/{run_id}/report.pdf", response_class=Response)
def download_report(
    run_id: uuid.UUID,
    request: Request,
    db: DbSession,
    organization_id: OrganizationId,
    user: AuthenticatedUser,
    lang: Annotated[Language, Query()] = "en",
) -> Response:
    """The PDF proof report of a finished run."""
    record = get_evidence_record(db, run_id, organization_id)
    # Never print a record that was changed as proof.
    if compute_hash(record.content) != record.content_hash:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "evidence_tampered",
            "The evidence record of this check run was changed, so no report can be made.",
        )
    # Notes (S6.4) are printed in their own section; the hash stays the record's.
    notes = [
        {
            "decision": note.decision,
            "text": note.text,
            "author": {
                "id": note.author_id,
                "name": note.author_name,
                "email": note.author_email,
            },
            "created_at": utc(note.created_at),
        }
        for note in notes_of(db, run_id)
    ]
    pdf = render_report(
        json.loads(record.content), record.content_hash, lang, notes=notes
    )

    # Like the CSV export of the security log, a downloaded report is logged.
    record_event(
        db,
        organization_id=organization_id,
        event_type=EventType.DATA_EXPORTED,
        actor=user,
        summary=f"Check report exported (PDF, {lang})",
        ip_address=request.client.host if request.client else None,
        details={"export": "check_report", "run_id": str(run_id), "language": lang},
    )
    db.commit()

    name = "pruefbericht" if lang == "de" else "check-report"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{name}-{str(run_id)[:8]}.pdf"'
        },
    )
