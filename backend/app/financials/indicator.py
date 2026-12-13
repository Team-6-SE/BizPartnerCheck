"""Financial risk indicator of a partner (S8.2, indicator rules).

Pure rules on the partner's latest annual statement (app/financials/source.py):

    NEGATIVE_EQUITY     equity below zero
    LOW_EQUITY_RATIO    equity / total assets below FINANCIAL_EQUITY_RATIO_MIN_PERCENT
                        (default 8 %, the Austrian URG reorganisation threshold)
    LATE_FILING         the statement was filed after its deadline: the balance sheet
                        date plus FINANCIAL_FILING_DEADLINE_MONTHS (default 9, UGB § 277)
    MISSING_FILING      the next statement is overdue: the following fiscal year's
                        deadline has passed and no newer statement is there

The thresholds are settings, not code. A wrong value stops the API start.

The indicator is one of:

    RISK       at least one rule applies
    NO_SIGNS   a statement was found and no rule applies
    NO_DATA    no statement, or it could not be read. Never shown as low risk.

Like every risk hint (E8) it is information next to the check result: it never
changes the overall traffic light. Details: docs/financial-risk.md
"""

import calendar
import logging
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from app.financials.source import FinancialStatement, FinancialStatementSource
from app.partners.vat import is_foreign

logger = logging.getLogger(__name__)

# Statements are Austrian, so "today" is the day in Vienna.
VIENNA = ZoneInfo("Europe/Vienna")

RATIO_ENV = "FINANCIAL_EQUITY_RATIO_MIN_PERCENT"
DEADLINE_ENV = "FINANCIAL_FILING_DEADLINE_MONTHS"
DEFAULT_RATIO_MIN_PERCENT = Decimal("8")
DEFAULT_DEADLINE_MONTHS = 9
# A fiscal year is twelve months, so the next statement is due a year later.
FISCAL_YEAR_MONTHS = 12

State = Literal["RISK", "NO_SIGNS", "NO_DATA"]
NoDataReason = Literal[
    "no_statement", "no_register_number", "not_austrian", "source_failed"
]
SignalCode = Literal[
    "NEGATIVE_EQUITY", "LOW_EQUITY_RATIO", "LATE_FILING", "MISSING_FILING"
]

NO_DATA_EXPLANATION: dict[str, str] = {
    "no_statement": (
        "No financial statement was found for this partner. This is not a sign of "
        "low risk: the financial situation is unknown."
    ),
    "no_register_number": (
        "The partner has no company register number, so no financial statement "
        "could be looked up. The financial situation is unknown."
    ),
    "not_austrian": (
        "Financial statements are only looked up for Austrian companies. The "
        "financial situation is unknown."
    ),
    "source_failed": (
        "The financial statement could not be read. The financial situation is "
        "unknown. Please check again later."
    ),
}


NO_SIGNS_EXPLANATION = (
    "The {year} statement shows no sign of financial risk under the configured rules."
)


class InvalidThresholds(ValueError):
    """A FINANCIAL_* setting is wrong; the API does not start with it."""


@dataclass(frozen=True)
class Thresholds:
    equity_ratio_min_percent: Decimal = DEFAULT_RATIO_MIN_PERCENT
    filing_deadline_months: int = DEFAULT_DEADLINE_MONTHS

    def __post_init__(self) -> None:
        if not Decimal(0) <= self.equity_ratio_min_percent <= Decimal(100):
            raise InvalidThresholds(f"{RATIO_ENV} must be between 0 and 100.")
        if not 1 <= self.filing_deadline_months <= 36:
            raise InvalidThresholds(f"{DEADLINE_ENV} must be between 1 and 36.")

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Thresholds":
        env = os.environ if environ is None else environ
        ratio = env.get(RATIO_ENV, "").strip()
        months = env.get(DEADLINE_ENV, "").strip()
        try:
            ratio_value = Decimal(ratio) if ratio else DEFAULT_RATIO_MIN_PERCENT
            if not ratio_value.is_finite():
                raise ValueError
        except (ArithmeticError, ValueError):
            raise InvalidThresholds(
                f"{RATIO_ENV}={ratio!r} is not a number, e.g. 8 or 7.5."
            ) from None
        try:
            months_value = int(months) if months else DEFAULT_DEADLINE_MONTHS
        except ValueError:
            raise InvalidThresholds(
                f"{DEADLINE_ENV}={months!r} is not a whole number of months."
            ) from None
        return cls(ratio_value, months_value)


class ThresholdsRead(BaseModel):
    """The thresholds the indicator was made with (stored with it)."""

    equity_ratio_min_percent: float
    filing_deadline_months: int


class StatementRead(BaseModel):
    """The figures of the statement the indicator is based on."""

    fiscal_year: int
    balance_sheet_date: date
    # null: the source does not say when it was filed.
    filed_at: date | None
    # The last day to file it (balance sheet date + deadline).
    filing_due_on: date
    currency: str
    equity: float
    total_assets: float
    # Equity / total assets in percent, one decimal; null if total assets are not > 0.
    equity_ratio_percent: float | None


class SignalRead(BaseModel):
    """One rule that applies."""

    code: SignalCode
    explanation: str


class FinancialIndicator(BaseModel):
    """The financial risk indicator of one check run (S8.2)."""

    state: State
    # Why there is no data; null unless state is NO_DATA.
    no_data_reason: NoDataReason | None = None
    # One or two sentences for people (English; the web app builds its own texts).
    explanation: str
    # The latest statement; null when there is none (NO_DATA).
    statement: StatementRead | None = None
    signals: list[SignalRead] = []
    thresholds: ThresholdsRead
    # Where the statement came from, e.g. "FAKE".
    source: str
    # True: sample figures, not real data.
    fake: bool = False
    retrieved_at: datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def add_months(day: date, months: int) -> date:
    """The same day `months` later; the last day of the month if it is shorter."""
    month_index = day.month - 1 + months
    year, month = day.year + month_index // 12, month_index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def equity_ratio(statement: FinancialStatement) -> Decimal | None:
    if statement.total_assets <= 0:
        return None
    return statement.equity / statement.total_assets * 100


def _money(value: Decimal, currency: str) -> str:
    return f"{value:,.0f} {currency}"


def _day(value: date) -> str:
    return f"{value:%d.%m.%Y}"


def signals(
    statement: FinancialStatement, thresholds: Thresholds, today: date
) -> list[SignalRead]:
    """The rules that apply to the statement, in a fixed order."""
    found: list[SignalRead] = []
    year = statement.fiscal_year
    if statement.equity < 0:
        amount = _money(statement.equity, statement.currency)
        found.append(
            SignalRead(
                code="NEGATIVE_EQUITY",
                explanation=f"Equity is negative ({amount} in {year}).",
            )
        )
    ratio = equity_ratio(statement)
    if ratio is not None and ratio < thresholds.equity_ratio_min_percent:
        percent = f"{ratio:.1f}"
        minimum = f"{thresholds.equity_ratio_min_percent:g}"
        found.append(
            SignalRead(
                code="LOW_EQUITY_RATIO",
                explanation=(
                    f"The equity ratio is {percent} % in {year}, below {minimum} %."
                ),
            )
        )
    deadline = add_months(
        statement.balance_sheet_date, thresholds.filing_deadline_months
    )
    if statement.filed_at is not None and statement.filed_at > deadline:
        filed, due = _day(statement.filed_at), _day(deadline)
        found.append(
            SignalRead(
                code="LATE_FILING",
                explanation=(
                    f"The {year} statement was filed on {filed}, after its "
                    f"deadline of {due}."
                ),
            )
        )
    next_deadline = add_months(deadline, FISCAL_YEAR_MONTHS)
    if today > next_deadline:
        due = _day(next_deadline)
        found.append(
            SignalRead(
                code="MISSING_FILING",
                explanation=(
                    f"No statement after {year} was found, although the next one "
                    f"was due by {due}."
                ),
            )
        )
    return found


def evaluate(
    statement: FinancialStatement | None,
    thresholds: Thresholds,
    *,
    source: str,
    fake: bool,
    retrieved_at: datetime,
    no_data_reason: NoDataReason = "no_statement",
) -> FinancialIndicator:
    """The indicator for a statement (None: no statement, so NO_DATA)."""
    common = {
        "thresholds": ThresholdsRead(
            equity_ratio_min_percent=float(thresholds.equity_ratio_min_percent),
            filing_deadline_months=thresholds.filing_deadline_months,
        ),
        "source": source,
        "fake": fake,
        "retrieved_at": retrieved_at,
    }
    if statement is None:
        return FinancialIndicator(
            state="NO_DATA",
            no_data_reason=no_data_reason,
            explanation=NO_DATA_EXPLANATION[no_data_reason],
            **common,
        )
    today = retrieved_at.astimezone(VIENNA).date()
    found = signals(statement, thresholds, today)
    ratio = equity_ratio(statement)
    figures = StatementRead(
        fiscal_year=statement.fiscal_year,
        balance_sheet_date=statement.balance_sheet_date,
        filed_at=statement.filed_at,
        filing_due_on=add_months(
            statement.balance_sheet_date, thresholds.filing_deadline_months
        ),
        currency=statement.currency,
        equity=float(statement.equity),
        total_assets=float(statement.total_assets),
        equity_ratio_percent=(float(round(ratio, 1)) if ratio is not None else None),
    )
    if found:
        explanation = " ".join(signal.explanation for signal in found)
    else:
        explanation = NO_SIGNS_EXPLANATION.format(year=statement.fiscal_year)
    return FinancialIndicator(
        state="RISK" if found else "NO_SIGNS",
        explanation=explanation,
        statement=figures,
        signals=found,
        **common,
    )


def financial_indicator(
    source: FinancialStatementSource,
    *,
    vat_number: str | None,
    register_number: str | None,
    thresholds: Thresholds | None = None,
    now: Callable[[], datetime] | None = None,
) -> FinancialIndicator:
    """Look up the partner's latest statement and apply the rules. Never raises."""
    thresholds = thresholds or Thresholds.from_env()
    now = now or utc_now
    context = {"source": source.name, "fake": source.fake}
    if is_foreign(vat_number):
        return evaluate(
            None,
            thresholds,
            retrieved_at=now(),
            no_data_reason="not_austrian",
            **context,
        )
    if not register_number:
        return evaluate(
            None,
            thresholds,
            retrieved_at=now(),
            no_data_reason="no_register_number",
            **context,
        )
    try:
        statement = source.latest_statement(register_number)
    except Exception:
        logger.exception("financial statement of %s could not be read", register_number)
        return evaluate(
            None,
            thresholds,
            retrieved_at=now(),
            no_data_reason="source_failed",
            **context,
        )
    return evaluate(statement, thresholds, retrieved_at=now(), **context)
