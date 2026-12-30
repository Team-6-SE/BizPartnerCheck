#!/usr/bin/env python3
"""Fill a demo organization with partners, checks and notes (SCRUM-254, S10.4).

Before a demo, the organization should not be empty: the dashboard, the history, the
partner pages and the result pages need something to show. This script adds five
demo partners through the Check API, runs one check for each (with required licences
for some) and writes a note with a decision on two of them. It uses the same API
token as ERP software would, so it works on any server, without database access.

Best results on a server with the fake sources and sample financial statements
(see docs/demo-script.md):

    VIES_ADAPTER=fake-ok  HFU_ADAPTER=fake-ok  FIRMENBUCH_ADAPTER=fake-ok
    GISA_ADAPTER=fake-ok  FINANCIALS_SOURCE=fake

With real sources the script works too, but the numbers below are invented, so
the results will say "not found" or "invalid".

Settings (environment variables), as for check_client.py:

    BPC_BASE_URL       e.g. https://staging.example.com (default http://localhost:8000)
    BPC_TOKEN_URL      the token URL shown when the API token was created
    BPC_CLIENT_ID      the client ID of the API token (scope "Run checks and read results")
    BPC_CLIENT_SECRET  its secret

Usage:

    python seed_demo.py             # add the demo data
    python seed_demo.py --dry-run   # only show what would be added

Running it again is safe: every check has a fixed Idempotency-Key, so the same
checks come back instead of new ones, and a note is only added to a check that has
none yet.

Exit code: 0 when everything was added, 1 when a check failed, 2 for missing settings.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys
from dataclasses import dataclass, field
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import check_client  # noqa: E402  (the example client next to this file)
from check_client import ApiError, Client, Transport, urllib_transport  # noqa: E402

API = "/api/v1"
KEY_PREFIX = "demo-seed-v1"


@dataclass(frozen=True)
class DemoPartner:
    name: str
    vat_number: str | None
    company_register_number: str | None
    shows: str
    trades: tuple[str, ...] = ()
    note: dict[str, str] = field(default_factory=dict)

    def body(self) -> dict[str, Any]:
        body: dict[str, Any] = {"company_name": self.name}
        if self.vat_number:
            body["vat_number"] = self.vat_number
        if self.company_register_number:
            body["company_register_number"] = self.company_register_number
        if self.trades:
            body["required_trades"] = list(self.trades)
        return body


# The FNs match backend/app/financials/sample_statements.json, so each partner shows
# a different financial indicator when FINANCIALS_SOURCE=fake.
DEMO_PARTNERS: tuple[DemoPartner, ...] = (
    DemoPartner(
        name="Muster Bau GmbH",
        vat_number="ATU12345678",
        company_register_number="123456a",
        trades=("baumeister",),
        shows="all sources fine, Baumeister licence held, no signs of financial risk",
        note={
            "decision": "APPROVED",
            "text": "Demo: all sources fine and the Baumeister licence is active. Contract can be signed.",
        },
    ),
    DemoPartner(
        name="Fassadenbau Huber GmbH",
        vat_number="ATU23456789",
        company_register_number="234567b",
        trades=("baumeister", "dachdecker"),
        shows="Dachdecker licence missing, negative equity",
        note={
            "decision": "ON_HOLD",
            "text": "Demo: roofing licence missing and negative equity. Asked the partner for the licence and the latest annual statement.",
        },
    ),
    DemoPartner(
        name="Elektro Gruber GmbH",
        vat_number="ATU34567890",
        company_register_number="345678c",
        trades=("elektrotechnik",),
        shows="Elektrotechnik licence missing, low equity ratio",
    ),
    DemoPartner(
        name="Trockenbau Novak GmbH",
        vat_number="ATU45678901",
        company_register_number="456789d",
        shows="annual statement overdue",
    ),
    DemoPartner(
        name="Rheinland Gerüstbau GmbH",
        vat_number="DE123456789",
        company_register_number=None,
        shows="partner from Germany: VIES and BMF list only",
    ),
)


def idempotency_key(index: int) -> str:
    return f"{KEY_PREFIX}-{index + 1}"


def seed(client: Client, partners: tuple[DemoPartner, ...] = DEMO_PARTNERS) -> int:
    """Add the partners, run their checks and write the notes. Returns the exit code."""
    failed = 0
    for index, partner in enumerate(partners):
        print(f"{partner.name}: {partner.shows}")
        try:
            check = client.start_check(partner.body(), idempotency_key(index))
            check = client.wait_for(check)
            overall = (check["run"].get("overall") or {}).get("level", "-")
            print(f"  check {check['check_id']}: {check['status']}, overall {overall}")
            if partner.note:
                add_note_once(client, check["check_id"], partner.note)
        except (ApiError, TimeoutError, OSError) as error:
            print(f"  Error: {error}", file=sys.stderr)
            failed += 1
    if failed:
        print(
            f"{failed} of {len(partners)} partners could not be checked.",
            file=sys.stderr,
        )
        return 1
    print(f"Done: {len(partners)} demo partners with their checks.")
    return 0


def add_note_once(client: Client, check_id: str, note: dict[str, str]) -> None:
    path = f"{API}/runs/{check_id}/notes"
    existing = client.request("GET", path).json() or []
    if existing:
        print(f"  note: already there ({len(existing)})")
        return
    client.request("POST", path, note)
    print(f"  note: {note['decision']}")


def main(argv: list[str] | None = None, transport: Transport = urllib_transport) -> int:
    parser = argparse.ArgumentParser(
        description="Add demo partners, checks and notes to a BizPartnerCheck organization."
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="only show what would be added"
    )
    args = parser.parse_args(argv)

    if args.dry_run:
        for index, partner in enumerate(DEMO_PARTNERS):
            print(f"{idempotency_key(index)}  {partner.body()}")
            print(f"    shows: {partner.shows}")
        return 0

    settings = {
        name: os.environ.get(name, "")
        for name in ("BPC_TOKEN_URL", "BPC_CLIENT_ID", "BPC_CLIENT_SECRET")
    }
    missing = [name for name, value in settings.items() if not value]
    if missing:
        print(
            f"Please set {', '.join(missing)} (see the top of this file).",
            file=sys.stderr,
        )
        return 2

    client = Client(
        base_url=os.environ.get("BPC_BASE_URL", "http://localhost:8000").rstrip("/"),
        token_url=settings["BPC_TOKEN_URL"],
        client_id=settings["BPC_CLIENT_ID"],
        client_secret=settings["BPC_CLIENT_SECRET"],
        transport=transport,
        sleep=check_client.time.sleep,
    )
    return seed(client)


if __name__ == "__main__":
    sys.exit(main())
