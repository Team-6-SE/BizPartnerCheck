"""Tamper-proof evidence records of finished check runs (S6.1).

When a run finishes, record_evidence() saves everything about it (who started it, the
inputs, every result and the overall result) as canonical JSON together with its
SHA-256 hash. The table is append-only (database trigger in the migration).
Details: docs/evidence-records.md
"""

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.checks.licences import compare_run
from app.checks.overall import (
    DISCLAIMER,
    overall_result,
    register_sources_apply,
    sources_left_out,
)
from app.db.models import CheckResult, CheckRun, EvidenceRecord, Organization, Partner

HASH_ALGORITHM = "sha256"


def utc(value: datetime | None) -> str | None:
    """2026-11-28T09:00:04.000000Z"""
    if value is None:
        return None
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def canonical_json(content: dict[str, Any]) -> str:
    # Sorted keys and no spaces, so the same record always gives the same text.
    return json.dumps(
        content, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def compute_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_data(db: Session, run_id: uuid.UUID) -> dict[str, Any]:
    """The run and its results, read from the database."""
    run = db.get(CheckRun, run_id)
    results = db.scalars(select(CheckResult).where(CheckResult.run_id == run_id)).all()
    order = {source: index for index, source in enumerate(run.sources)}
    results = sorted(results, key=lambda r: order.get(r.source, len(order)))
    data: dict[str, Any] = {
        "run_id": str(run.id),
        "partner_id": str(run.partner_id),
        "status": run.status,
        "sources": list(run.sources),
        "started_at": utc(run.started_at),
        "finished_at": utc(run.finished_at),
        # Only users can start runs for now (no API tokens yet). Name and e-mail are
        # empty for runs started before they were saved, or by a token without them.
        "started_by": {
            "type": "user",
            "id": run.started_by,
            "name": run.started_by_name,
            "email": run.started_by_email,
        },
        "results": [
            {
                "result_id": str(r.id),
                "source": r.source,
                "status": r.status,
                "retrieved_at": utc(r.checked_at),
                "list_version": utc(r.data_as_of),  # e.g. BMF: last import
                "explanation": r.explanation,
                "raw_answer": r.raw_response,
            }
            for r in results
        ],
    }
    # Only when chosen (S4.7), so records of runs without them stay as they were.
    if run.required_trades:
        data["required_trades"] = list(run.required_trades)
    # Only when a financial source is set up (S8.2), for the same reason.
    if run.financial_indicator is not None:
        data["financial_indicator"] = run.financial_indicator
    return data


def record_evidence(
    db: Session, run: CheckRun, *, now: datetime | None = None
) -> EvidenceRecord:
    """Save the evidence record of a finished run. The caller commits."""
    db.flush()
    data = run_data(db, run.id)
    partner = db.get(Partner, run.partner_id)
    organization = db.get(Organization, run.organization_id)
    overall = overall_result(
        data["sources"],
        {r["source"]: r["status"] for r in data["results"]},
        not_checked=sources_left_out(
            data["sources"],
            register_sources_apply(partner.vat_number, partner.company_register_number),
        ),
    )

    record = EvidenceRecord(
        id=uuid.uuid4(),
        organization_id=run.organization_id,
        run_id=run.id,
        recorded_at=now or datetime.now(UTC),
        hash_algorithm=HASH_ALGORITHM,
    )
    content = {
        "record_id": str(record.id),
        "recorded_at": utc(record.recorded_at),
        "organization_id": str(run.organization_id),
        **data,
        # The partner as it was at the end of the run (it can be edited later).
        "inputs": {
            "vat_number": partner.vat_number,
            "company_register_number": partner.company_register_number,
            "company_name": partner.company_name,
            "requester_vat_number": organization.vat_number,
        },
        "overall": {
            "level": overall.level.value,
            "summary": overall.summary,
            "reasons": [
                {
                    "source": r.source,
                    "status": r.status.value if r.status else None,
                    "level": r.level.value,
                }
                for r in overall.reasons
            ],
            "not_checked": list(overall.not_checked),
            "disclaimer": DISCLAIMER,
        },
    }
    required = compare_run(
        run, db.scalars(select(CheckResult).where(CheckResult.run_id == run.id)).all()
    )
    if required:
        # What the screen showed (S4.7). Not compared by verify: the catalogue can change.
        content["required_licences"] = [r.model_dump() for r in required]
    from app.checks.person_warning import warnings_for_results

    results = db.scalars(select(CheckResult).where(CheckResult.run_id == run.id)).all()
    content["person_warnings"] = warnings_for_results(results, db)

    # Stored as text, not JSONB: the hash is over exactly these characters.
    record.content = canonical_json(content)
    record.content_hash = compute_hash(record.content)
    db.add(record)
    return record


def verify_evidence(db: Session, record: EvidenceRecord) -> dict[str, Any]:
    """Check the hash, and compare the record with the run and results in the database.

    Inputs and the overall result are not compared: the partner can be edited and the
    rules changed later, the record keeps what was true at the time.
    """
    computed = compute_hash(record.content)
    hash_valid = computed == record.content_hash
    saved = json.loads(record.content)
    # Through canonical_json, so both sides are the same kind of JSON values.
    current = json.loads(canonical_json(run_data(db, record.run_id)))
    differences = [key for key in current if saved.get(key) != current[key]]
    return {
        "valid": hash_valid and not differences,
        "hash_valid": hash_valid,
        "matches_stored_run": not differences,
        "stored_hash": record.content_hash,
        "computed_hash": computed,
        "differences": differences,
    }
