"""Name-only, review-required BMF person matches. No automated decision."""

from sqlalchemy import select
from app.bmf.names import normalize_name
from app.db.models import BmfListEntry

_TITLES = {
    "mag",
    "dr",
    "ing",
    "di",
    "dipl",
    "mba",
    "bsc",
    "msc",
    "ba",
    "ma",
    "phd",
    "prof",
    "univ",
    "fh",
    "llm",
}


def name_words(name: str) -> frozenset[str]:
    return frozenset(
        word for word in normalize_name(name).split() if word not in _TITLES
    )


def match_persons(persons: list[dict], bmf_entries: list[dict]) -> list[dict]:
    warnings, seen = [], set()
    for person in persons:
        name = person.get("name")
        if not isinstance(name, str) or len(name_words(name)) < 2:
            continue
        words = name_words(name)
        for entry in bmf_entries:
            if entry.get("birth_date") is None or entry.get("removed_at") is not None:
                continue
            listed = entry.get("name")
            if not isinstance(listed, str) or name_words(listed) != words:
                continue
            key = (
                tuple(sorted(words)),
                person.get("role"),
                person.get("source"),
                listed,
            )
            if key in seen:
                continue
            seen.add(key)
            decision = entry.get("decision_final_on")
            warnings.append(
                {
                    "person": name,
                    "role": person.get("role") or "Unknown",
                    "source": person.get("source") or "Unknown",
                    "status": "needs_review",
                    "reason": "Possible BMF name match. Identity not confirmed.",
                    "fake_company": {
                        "name": listed,
                        "address": entry.get("address") or "",
                        "decision_date": decision.isoformat()
                        if hasattr(decision, "isoformat")
                        else (str(decision) if decision else ""),
                    },
                }
            )
    return warnings


def warnings_for_results(results: list, db) -> list[dict]:
    raw = {
        r.source.upper(): r.raw_response
        for r in results
        if isinstance(r.raw_response, dict)
    }
    persons = raw.get("FIRMENBUCH", {}).get("persons", [])
    if not isinstance(persons, list):
        return []
    persons = [
        p
        for p in persons
        if isinstance(p, dict)
        and isinstance(p.get("name"), str)
        and len(name_words(p["name"])) >= 2
    ]
    if not persons:
        return []
    # Normalized-name SQL equality would miss surname-first BMF records.
    entries = db.scalars(
        select(BmfListEntry).where(
            BmfListEntry.birth_date.is_not(None), BmfListEntry.removed_at.is_(None)
        )
    ).all()
    return match_persons(
        [{**p, "source": "FIRMENBUCH"} for p in persons],
        [
            {
                "name": e.name,
                "birth_date": e.birth_date,
                "removed_at": e.removed_at,
                "address": getattr(e, "address", None),
                "decision_final_on": getattr(e, "decision_final_on", None),
            }
            for e in entries
        ],
    )
