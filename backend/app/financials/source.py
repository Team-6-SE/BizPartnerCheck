"""Where financial statements come from (S8.2, data access).

The financial risk indicator only needs a partner's latest annual statement: its year,
balance sheet date, filing date, equity and total assets. Every data source gives this
through one small interface, FinancialStatementSource, so the rules in
app/financials/indicator.py never depend on a particular provider.

No real source is connected yet: the Firmenbuch adapter only reads the short extract
(Kurzinformation), which has no figures. Until the team chooses a provider, only the
fake source exists. It reads sample statements from sample_statements.json.

Choose the source with FINANCIALS_SOURCE:

    FINANCIALS_SOURCE=           (empty, default) no source: runs have no indicator
    FINANCIALS_SOURCE=fake       the sample statements, marked "fake" in every result

An unknown value stops the API start, so a typo does not silently switch it off.
Details: docs/financial-risk.md
"""

import json
import logging
import os
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.partners.register import normalize_register_number

logger = logging.getLogger(__name__)

ENV_NAME = "FINANCIALS_SOURCE"
FAKE = "fake"
SAMPLE_FILE = Path(__file__).parent / "sample_statements.json"


@dataclass(frozen=True)
class FinancialStatement:
    """One annual statement of a company, with the figures the rules need."""

    fiscal_year: int
    # The end of the fiscal year (Bilanzstichtag).
    balance_sheet_date: date
    # When the statement was filed with the register; None if the source does not say.
    filed_at: date | None
    # Equity (Eigenkapital) and total assets (Bilanzsumme), in `currency`.
    equity: Decimal
    total_assets: Decimal
    currency: str = "EUR"


class FinancialStatementSource(ABC):
    """A provider of financial statements. Implement this for a real source."""

    #: Short name stored with every indicator, e.g. "FAKE".
    name: str
    #: True for sources that do not give real data (tests, staging, demos).
    fake: bool = False

    @abstractmethod
    def latest_statement(self, register_number: str) -> FinancialStatement | None:
        """The newest statement of the company, or None if the source has none.

        Raise an exception when the source cannot be asked: that is shown as
        "no data", never as a company without risk.
        """


class FakeFinancialSource(FinancialStatementSource):
    """Sample statements from a JSON file (no network)."""

    name = "FAKE"
    fake = True

    def __init__(self, path: Path = SAMPLE_FILE) -> None:
        data = json.loads(path.read_text(encoding="utf-8"))
        self._statements: dict[str, list[dict[str, Any]]] = data["statements"]

    def latest_statement(self, register_number: str) -> FinancialStatement | None:
        entries = self._statements.get(normalize_register_number(register_number))
        if not entries:
            return None
        newest = max(entries, key=lambda entry: entry["balance_sheet_date"])
        return statement_from_dict(newest)


def statement_from_dict(entry: Mapping[str, Any]) -> FinancialStatement:
    filed_at = entry.get("filed_at")
    return FinancialStatement(
        fiscal_year=int(entry["fiscal_year"]),
        balance_sheet_date=date.fromisoformat(entry["balance_sheet_date"]),
        filed_at=date.fromisoformat(filed_at) if filed_at else None,
        equity=Decimal(str(entry["equity"])),
        total_assets=Decimal(str(entry["total_assets"])),
        currency=entry.get("currency") or "EUR",
    )


class UnknownSourceSetting(ValueError):
    pass


def source_setting(environ: Mapping[str, str] | None = None) -> str | None:
    """The chosen source ("fake"), or None when none is set up."""
    env = os.environ if environ is None else environ
    setting = env.get(ENV_NAME, "").strip().lower()
    if setting in ("", "none", "off"):
        return None
    if setting == FAKE:
        return FAKE
    raise UnknownSourceSetting(
        f"{ENV_NAME}={setting!r} is not known. Leave it empty or use {FAKE!r}."
    )


def check_source_setting(environ: Mapping[str, str] | None = None) -> None:
    """Run once at startup: stop on an unknown value, warn when the fake is active."""
    if source_setting(environ) == FAKE:
        logger.warning(
            "Financial statements: FAKE source active (%s=fake). Indicators use "
            'sample figures and are marked "fake": true.',
            ENV_NAME,
        )


def get_financial_source(
    environ: Mapping[str, str] | None = None,
) -> FinancialStatementSource | None:
    """The configured source, or None (runs then have no financial indicator)."""
    if source_setting(environ) == FAKE:
        return FakeFinancialSource()
    return None
