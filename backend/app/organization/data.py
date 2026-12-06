"""Retention and deletion of an organisation's data (S6.5).

Retention: check runs that finished longer ago than the retention period (default 7
years, EVIDENCE_RETENTION_YEARS) are deleted with their results, evidence records and
notes. The job runs once a day while the API runs (retention_schedule, like the BMF
import). Evidence records are append-only; they are deleted through the explicit
path the trigger allows (SET LOCAL bizpartnercheck.allow_evidence_delete), never with
TRUNCATE.

Deletion: delete_organization_data removes everything stored for one organisation. It
is used by the organisation admin (app/organization/router.py) and by the platform
admin (app/platform/router.py, SCRUM-50). Details: docs/data-retention.md
"""

import asyncio
import contextlib
import logging
import os
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.checks.runs import RUNNING
from app.db.models import (
    ApiIdempotencyKey,
    ApiToken,
    CheckNote,
    CheckResult,
    CheckRun,
    EvidenceRecord,
    Partner,
    SecurityEvent,
)
from app.db.session import SessionLocal

logger = logging.getLogger(__name__)

DEFAULT_RETENTION_YEARS = 7
DEFAULT_INTERVAL_SECONDS = 24 * 60 * 60
FIRST_RUN_AFTER_SECONDS = 60


def retention_years() -> int:
    """EVIDENCE_RETENTION_YEARS, or 7 (Austrian retention period for business records)."""
    raw = os.environ.get("EVIDENCE_RETENTION_YEARS", "")
    try:
        years = int(raw) if raw.strip() else DEFAULT_RETENTION_YEARS
    except ValueError:
        logger.warning("Ignoring EVIDENCE_RETENTION_YEARS=%r (not a number)", raw)
        return DEFAULT_RETENTION_YEARS
    return max(1, years)


def retention_cutoff(now: datetime, years: int) -> datetime:
    """The same day `years` years ago (29 February becomes 28 February)."""
    try:
        return now.replace(year=now.year - years)
    except ValueError:
        return now.replace(year=now.year - years, day=28)


def _delete_evidence(db: Session, condition) -> int:
    """Delete evidence records through the one path the append-only trigger allows.

    The permission is switched on for this statement only and off again right after,
    so nothing else in the transaction can delete a record by accident.
    """
    db.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'on'"))
    try:
        return db.execute(delete(EvidenceRecord).where(condition)).rowcount
    finally:
        db.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'off'"))


def _delete_runs(db: Session, run_ids) -> dict[str, int]:
    """Delete these runs with everything that belongs to them; returns the counts."""
    counts = {
        "notes": db.execute(
            delete(CheckNote).where(CheckNote.run_id.in_(run_ids))
        ).rowcount,
        "results": db.execute(
            delete(CheckResult).where(CheckResult.run_id.in_(run_ids))
        ).rowcount,
    }
    counts["evidence_records"] = _delete_evidence(
        db, EvidenceRecord.run_id.in_(run_ids)
    )
    db.execute(delete(ApiIdempotencyKey).where(ApiIdempotencyKey.run_id.in_(run_ids)))
    counts["runs"] = db.execute(
        delete(CheckRun).where(CheckRun.id.in_(run_ids))
    ).rowcount
    return counts


def apply_retention(
    db: Session, *, now: datetime | None = None, years: int | None = None
) -> dict[str, int]:
    """Delete check runs (and their results, records and notes) older than the retention period.

    A run counts by its finish time; running runs are never deleted. Single-source
    results from before check runs existed count by their check time.
    """
    years = years or retention_years()
    cutoff = retention_cutoff(now or datetime.now(UTC), years)
    old_runs = select(CheckRun.id).where(
        CheckRun.status != RUNNING, CheckRun.finished_at < cutoff
    )
    counts = _delete_runs(db, old_runs)
    counts["results"] += db.execute(
        delete(CheckResult).where(
            CheckResult.run_id.is_(None), CheckResult.checked_at < cutoff
        )
    ).rowcount
    db.commit()
    if any(counts.values()):
        logger.info(
            "Retention (%d years, before %s): deleted %d runs, %d results, "
            "%d evidence records, %d notes",
            years,
            cutoff.date().isoformat(),
            counts["runs"],
            counts["results"],
            counts["evidence_records"],
            counts["notes"],
        )
    return counts


def delete_organization_data(db: Session, organization_id: uuid.UUID) -> dict[str, int]:
    """Delete everything stored for one organisation, except the organisation row.

    The caller checks permissions and preconditions, writes the security event and
    deletes the organisation row, all in the same transaction, and commits.
    """
    run_ids = select(CheckRun.id).where(CheckRun.organization_id == organization_id)
    partner_ids = select(Partner.id).where(Partner.organization_id == organization_id)
    counts = _delete_runs(db, run_ids)
    # Notes are always linked to a run of the same organisation; this also catches any
    # that point elsewhere by mistake.
    counts["notes"] += db.execute(
        delete(CheckNote).where(CheckNote.organization_id == organization_id)
    ).rowcount
    counts["evidence_records"] += _delete_evidence(
        db, EvidenceRecord.organization_id == organization_id
    )
    # Single-source results without a run.
    counts["results"] += db.execute(
        delete(CheckResult).where(CheckResult.partner_id.in_(partner_ids))
    ).rowcount
    db.execute(
        delete(ApiIdempotencyKey).where(
            ApiIdempotencyKey.organization_id == organization_id
        )
    )
    counts["partners"] = db.execute(
        delete(Partner).where(Partner.organization_id == organization_id)
    ).rowcount
    counts["api_tokens"] = db.execute(
        delete(ApiToken).where(ApiToken.organization_id == organization_id)
    ).rowcount
    # The security log is append-only too; deleting needs the same explicit permission,
    # switched off again right after (the caller still writes the deletion event).
    db.execute(text("SET LOCAL bizpartnercheck.allow_security_event_delete = 'on'"))
    try:
        counts["security_events"] = db.execute(
            delete(SecurityEvent).where(
                SecurityEvent.organization_id == organization_id
            )
        ).rowcount
    finally:
        db.execute(
            text("SET LOCAL bizpartnercheck.allow_security_event_delete = 'off'")
        )
    return counts


def has_running_checks(db: Session, organization_id: uuid.UUID) -> bool:
    return bool(
        db.scalar(
            select(func.count(CheckRun.id)).where(
                CheckRun.organization_id == organization_id,
                CheckRun.status == RUNNING,
            )
        )
    )


def retention_interval() -> int:
    raw = os.environ.get("RETENTION_INTERVAL_SECONDS", "")
    try:
        return max(0, int(raw)) if raw.strip() else DEFAULT_INTERVAL_SECONDS
    except ValueError:
        logger.warning("Ignoring RETENTION_INTERVAL_SECONDS=%r (not a number)", raw)
        return DEFAULT_INTERVAL_SECONDS


def _run_once() -> None:
    with SessionLocal() as db:
        apply_retention(db)


async def _run_forever(interval: int) -> None:
    await asyncio.sleep(FIRST_RUN_AFTER_SECONDS)
    while True:
        try:
            await run_in_threadpool(_run_once)
        except Exception:  # e.g. database down: try again at the next interval
            logger.exception("Retention job failed")
        await asyncio.sleep(interval)


@contextlib.asynccontextmanager
async def retention_schedule() -> AsyncIterator[None]:
    """Runs the retention job once a day while the API is up (used in app/main.py).

    RETENTION_INTERVAL_SECONDS sets the interval; 0 switches it off (e.g. in tests).
    """
    interval = retention_interval()
    task = asyncio.create_task(_run_forever(interval)) if interval > 0 else None
    try:
        yield
    finally:
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
