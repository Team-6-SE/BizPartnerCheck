#!/usr/bin/env python3
"""Example client for the BizPartnerCheck API (SCRUM-217, T7.3.3).

Checks one business partner the way ERP software would: it gets an access token
with an API token, starts a check, polls it until it has finished, prints the
result and can save the PDF report. Only the Python standard library is used, so
it runs with any Python 3.10 or newer, without installing anything.

Settings (environment variables):

    BPC_BASE_URL       e.g. https://staging.example.com (default http://localhost:8000)
    BPC_TOKEN_URL      the token URL shown when the API token was created
    BPC_CLIENT_ID      the client ID of the API token (api-token-...)
    BPC_CLIENT_SECRET  its secret (shown only once, when the token was created)

Examples:

    python check_client.py --vat ATU12345678 --name "Muster Bau GmbH"
    python check_client.py --vat ATU12345678 --fn 123456a --trade baumeister \\
        --idempotency-key erp-order-4711 --pdf report.pdf

Exit code: 0 when the check has finished (whatever its result), 1 when it could
not be started or did not finish, 2 for wrong arguments or settings.

Step by step explanation: docs/developer-guide.md.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

API = "/api/v1"
# 60 requests per minute are allowed per API token; every 2 seconds uses 30.
POLL_SECONDS = 2.0
# A check normally takes a few seconds; the server stops waiting for a source at 30.
MAX_WAIT_SECONDS = 120.0
# How often a request is repeated after 429, 503 or a network error.
MAX_RETRIES = 4
FINISHED = ("complete", "incomplete")


@dataclass
class Answer:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body) if self.body else None


# (method, url, headers, body) -> Answer. Tests replace it with a fake.
Transport = Callable[[str, str, dict[str, str], bytes | None], Answer]


def urllib_transport(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> Answer:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return Answer(response.status, dict(response.headers), response.read())
    except urllib.error.HTTPError as error:
        return Answer(error.code, dict(error.headers), error.read())


class ApiError(Exception):
    """An error answer of the API: {"detail": {"code": ..., "message": ...}}."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code


@dataclass
class Client:
    base_url: str
    token_url: str
    client_id: str
    client_secret: str
    transport: Transport = urllib_transport
    sleep: Callable[[float], None] = time.sleep
    _access_token: str | None = field(default=None, repr=False)
    _expires_at: float = 0.0

    # --- Access token ----------------------------------------------------------

    def access_token(self) -> str:
        """A valid access token; a new one shortly before the old one expires."""
        if self._access_token is None or time.monotonic() > self._expires_at - 30:
            form = urllib.parse.urlencode(
                {
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                }
            ).encode()
            answer = self.transport(
                "POST",
                self.token_url,
                {"Content-Type": "application/x-www-form-urlencoded"},
                form,
            )
            if answer.status != 200:
                raise ApiError(
                    answer.status,
                    "token_refused",
                    "Keycloak did not give an access token. Check the client ID, "
                    "the secret and whether the API token was revoked.",
                )
            token = answer.json()
            self._access_token = token["access_token"]
            self._expires_at = time.monotonic() + token.get("expires_in", 300)
        return self._access_token

    # --- Requests --------------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Answer:
        """One API request, repeated after 429, 503 and network errors."""
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(MAX_RETRIES + 1):
            sent = {
                "Authorization": f"Bearer {self.access_token()}",
                "Accept": "application/json",
                **(headers or {}),
            }
            if data is not None:
                sent["Content-Type"] = "application/json"
            try:
                answer = self.transport(method, self.base_url + path, sent, data)
            except OSError:
                if attempt == MAX_RETRIES:
                    raise
                self.sleep(2**attempt)
                continue
            if answer.status == 401 and attempt == 0:
                # The access token expired early (e.g. the clocks differ): get a new one.
                self._access_token = None
                continue
            if answer.status in (429, 503) and attempt < MAX_RETRIES:
                retry_after = answer.headers.get("Retry-After") or answer.headers.get(
                    "retry-after"
                )
                self.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            if answer.status >= 400:
                detail = (answer.json() or {}).get("detail", {})
                raise ApiError(
                    answer.status,
                    detail.get("code", "unknown"),
                    detail.get("message", ""),
                )
            return answer
        raise AssertionError("not reached")

    # --- The check -------------------------------------------------------------

    def start_check(
        self, partner: dict[str, Any], idempotency_key: str | None = None
    ) -> dict[str, Any]:
        """POST /checks: 202 for a new check, 200 for a repeated Idempotency-Key."""
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        return self.request("POST", f"{API}/checks", partner, headers).json()

    def wait_for(self, check: dict[str, Any]) -> dict[str, Any]:
        """Poll the check until it has finished."""
        waited = 0.0
        while check["status"] not in FINISHED:
            if waited >= MAX_WAIT_SECONDS:
                raise TimeoutError(
                    f"The check {check['check_id']} has not finished after "
                    f"{MAX_WAIT_SECONDS:.0f} seconds."
                )
            self.sleep(POLL_SECONDS)
            waited += POLL_SECONDS
            check = self.request("GET", check["links"]["self"]).json()
        return check

    def report_pdf(self, check: dict[str, Any], language: str = "en") -> bytes:
        path = f"{check['links']['report_pdf']}?lang={language}"
        return self.request("GET", path, headers={"Accept": "application/pdf"}).body


def describe(check: dict[str, Any]) -> str:
    """The result as a few lines of text."""
    run = check["run"]
    overall = run.get("overall") or {}
    lines = [
        f"Check {check['check_id']} for partner {check['partner_id']}: {check['status']}",
        f"Overall: {overall.get('level', '-')}  {overall.get('summary', '')}",
    ]
    for result in run["results"]:
        lines.append(
            f"  {result['source']:<11} {result['status']:<15} {result['message']}"
        )
    for licence in run.get("required_licences", []):
        lines.append(f"  Trade {licence['name']}: {licence['state']}")
    if overall.get("disclaimer"):
        lines.append(overall["disclaimer"])
    return "\n".join(lines)


def main(argv: list[str] | None = None, transport: Transport = urllib_transport) -> int:
    parser = argparse.ArgumentParser(
        description="Check a business partner with the BizPartnerCheck API."
    )
    parser.add_argument("--vat", help="VAT number, e.g. ATU12345678")
    parser.add_argument("--fn", help="Austrian company register number, e.g. 123456a")
    parser.add_argument("--name", help="Company name (used only for a new partner)")
    parser.add_argument("--partner-id", help="Id of a partner you already know")
    parser.add_argument(
        "--trade",
        action="append",
        default=[],
        help="Trade the job needs, e.g. baumeister (GET /api/v1/trades); repeatable",
    )
    parser.add_argument("--idempotency-key", help="e.g. the id of the ERP order")
    parser.add_argument("--pdf", help="Save the PDF report to this file")
    parser.add_argument("--lang", choices=("en", "de"), default="en")
    args = parser.parse_args(argv)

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
    if not (args.vat or args.fn or args.partner_id):
        parser.print_usage(sys.stderr)
        print("Give --vat, --fn or --partner-id.", file=sys.stderr)
        return 2

    if args.partner_id:
        partner: dict[str, Any] = {"partner_id": args.partner_id}
    else:
        partner = {
            "vat_number": args.vat,
            "company_register_number": args.fn,
            "company_name": args.name,
        }
    if args.trade:
        partner["required_trades"] = args.trade

    client = Client(
        base_url=os.environ.get("BPC_BASE_URL", "http://localhost:8000").rstrip("/"),
        token_url=settings["BPC_TOKEN_URL"],
        client_id=settings["BPC_CLIENT_ID"],
        client_secret=settings["BPC_CLIENT_SECRET"],
        transport=transport,
    )
    try:
        check = client.start_check(partner, args.idempotency_key)
        print(f"Started check {check['check_id']} ({check['status']}).")
        check = client.wait_for(check)
        print(describe(check))
        if args.pdf:
            with open(args.pdf, "wb") as file:
                file.write(client.report_pdf(check, args.lang))
            print(f"Report saved to {args.pdf}.")
    except (ApiError, TimeoutError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
