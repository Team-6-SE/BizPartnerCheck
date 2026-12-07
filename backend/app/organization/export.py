"""Export of all checks of an organisation (S6.5), e.g. before it leaves the service.

One ZIP file with

    checks.json    every evidence record exactly as stored (canonical JSON and its hash,
                   so each one can still be verified), with its notes
    checks.csv     one line per check, for a spreadsheet
    reports/       the PDF proof report of every record, in the chosen language

Only finished runs have an evidence record; a run that is still running is not part of
the export. Details: docs/data-retention.md
"""

import csv
import io
import json
import uuid
import zipfile
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.checks.evidence import utc
from app.checks.notes import notes_for_report
from app.db.models import EvidenceRecord, Organization
from app.reports.pdf import Language, render_report

CSV_COLUMNS = [
    "run_id",
    "record_id",
    "recorded_at_utc",
    "company_name",
    "vat_number",
    "company_register_number",
    "run_status",
    "overall_level",
    "results",
    "started_by_name",
    "started_by_email",
    "latest_decision",
    "notes",
    "content_hash",
]
# A cell starting with one of these is a formula in Excel / LibreOffice.
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_START) else text


def _records(db: Session, organization_id: uuid.UUID) -> list[EvidenceRecord]:
    return list(
        db.scalars(
            select(EvidenceRecord)
            .where(EvidenceRecord.organization_id == organization_id)
            .order_by(EvidenceRecord.recorded_at, EvidenceRecord.id)
        )
    )


def _csv_row(
    content: dict[str, Any], notes: list[dict[str, Any]], content_hash: str
) -> list[str]:
    inputs = content.get("inputs") or {}
    started_by = content.get("started_by") or {}
    decisions = [note["decision"] for note in notes if note.get("decision")]
    results = "; ".join(
        f"{r['source']}={r['status']}" for r in content.get("results", [])
    )
    return [
        _cell(value)
        for value in (
            content.get("run_id"),
            content.get("record_id"),
            content.get("recorded_at"),
            inputs.get("company_name"),
            inputs.get("vat_number"),
            inputs.get("company_register_number"),
            content.get("status"),
            (content.get("overall") or {}).get("level"),
            results,
            started_by.get("name"),
            started_by.get("email"),
            decisions[-1] if decisions else None,
            len(notes),
            content_hash,
        )
    ]


def build_export(
    db: Session, organization: Organization, language: Language
) -> tuple[bytes, int]:
    """The ZIP file and the number of checks in it."""
    records = _records(db, organization.id)
    entries: list[dict[str, Any]] = []
    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    writer.writerow(CSV_COLUMNS)

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for record in records:
            content = json.loads(record.content)
            notes = notes_for_report(db, record.run_id)
            entries.append(
                {
                    "record_id": str(record.id),
                    "run_id": str(record.run_id),
                    "recorded_at": utc(record.recorded_at),
                    "hash_algorithm": record.hash_algorithm,
                    "content_hash": record.content_hash,
                    # The exact text that was hashed: SHA-256 of it = content_hash.
                    "canonical_json": record.content,
                    "content": content,
                    # Not part of the record or its hash (S6.4).
                    "notes": notes,
                }
            )
            writer.writerow(_csv_row(content, notes, record.content_hash))
            day = record.recorded_at.astimezone(UTC).date().isoformat()
            archive.writestr(
                f"reports/{day}_{record.run_id}.pdf",
                render_report(content, record.content_hash, language, notes=notes),
            )

        archive.writestr(
            "checks.json",
            json.dumps(
                {
                    "organization": {
                        "id": str(organization.id),
                        "name": organization.name,
                    },
                    "exported_at": utc(datetime.now(UTC)),
                    "checks": entries,
                },
                ensure_ascii=False,
                indent=2,
            ),
        )
        # BOM: Excel then reads umlauts correctly (like the security log export).
        archive.writestr("checks.csv", "﻿" + csv_buffer.getvalue())
    return zip_buffer.getvalue(), len(records)
