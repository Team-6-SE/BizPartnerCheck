from app.bmf.names import normalize_name


def match_persons(persons: list[dict], bmf_entries: list[dict]) -> list[dict]:
    """Find possible person matches without changing the overall result."""
    warnings = []
    seen = set()

    for person in persons:
        name = person.get("name")
        if not isinstance(name, str) or not name.strip():
            continue

        normalized = normalize_name(name)
        if len(normalized.split()) < 2:
            continue

        for entry in bmf_entries:
            if entry.get("removed_at") is not None:
                continue

            # Only individual BMF entries, not company-name matches.
            if entry.get("birth_date") is None:
                continue

            listed_name = entry.get("name")
            if not isinstance(listed_name, str):
                continue

            if normalized != normalize_name(listed_name):
                continue

            key = (normalized, person.get("role"), person.get("source"))
            if key in seen:
                continue

            seen.add(key)
            warnings.append(
                {
                    "person": name,
                    "role": person.get("role") or "Unknown",
                    "source": person.get("source") or "Unknown",
                    "status": "needs_review",
                    "reason": "Possible BMF name match. Identity not confirmed.",
                }
            )

    return warnings


def warnings_for_results(results: list, db) -> list[dict[str, str]]:
    """Snapshot possible BMF person matches for the completed run's evidence."""
    from sqlalchemy import select

    from app.bmf.names import normalize_name
    from app.db.models import BmfListEntry

    raw = {
        r.source.upper(): r.raw_response
        for r in results
        if isinstance(r.raw_response, dict)
    }
    persons = raw.get("FIRMENBUCH", {}).get("persons", [])
    if not isinstance(persons, list):
        return []
    names = {
        normalize_name(p["name"])
        for p in persons
        if isinstance(p, dict) and isinstance(p.get("name"), str)
    }
    if not names:
        return []
    entries = db.scalars(
        select(BmfListEntry).where(
            BmfListEntry.normalized_name.in_(names),
            BmfListEntry.birth_date.is_not(None),
            BmfListEntry.removed_at.is_(None),
        )
    ).all()
    return match_persons(
        [{**p, "source": "FIRMENBUCH"} for p in persons if isinstance(p, dict)],
        [
            {"name": e.name, "birth_date": e.birth_date, "removed_at": e.removed_at}
            for e in entries
        ],
    )
