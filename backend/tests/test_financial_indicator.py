"""Financial risk indicator (S8.2, SCRUM-66): data access, rules and display."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EvidenceRecord
from app.financials.indicator import (
    InvalidThresholds,
    Thresholds,
    add_months,
    evaluate,
    financial_indicator,
)
from app.financials.source import (
    FakeFinancialSource,
    FinancialStatement,
    FinancialStatementSource,
    UnknownSourceSetting,
    get_financial_source,
    source_setting,
)
from tests.test_report_pdf import download, pdf_text

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def statement(
    *,
    equity: str = "500000",
    total_assets: str = "2000000",
    year: int = 2025,
    filed_at: date | None = date(2026, 6, 30),
) -> FinancialStatement:
    return FinancialStatement(
        fiscal_year=year,
        balance_sheet_date=date(year, 12, 31),
        filed_at=filed_at,
        equity=Decimal(equity),
        total_assets=Decimal(total_assets),
    )


def indicator(item: FinancialStatement | None, thresholds: Thresholds | None = None):
    return evaluate(
        item,
        thresholds or Thresholds(),
        source="TEST",
        fake=False,
        retrieved_at=NOW,
    )


def codes(result) -> list[str]:
    return [signal.code for signal in result.signals]


class OneStatement(FinancialStatementSource):
    name = "TEST"

    def __init__(self, item: FinancialStatement | None = None, fail: bool = False):
        self.item = item
        self.fail = fail
        self.asked: list[str] = []

    def latest_statement(self, register_number: str) -> FinancialStatement | None:
        self.asked.append(register_number)
        if self.fail:
            raise ConnectionError("source down")
        return self.item


# --- rules -----------------------------------------------------------------------


def test_healthy_statement_shows_no_signs_with_its_figures() -> None:
    result = indicator(statement())

    assert result.state == "NO_SIGNS"
    assert result.signals == []
    assert result.statement is not None
    assert result.statement.fiscal_year == 2025
    assert result.statement.equity == 500000
    assert result.statement.total_assets == 2000000
    assert result.statement.equity_ratio_percent == 25.0
    assert result.statement.filing_due_on == date(2026, 9, 30)
    assert "2025" in result.explanation


def test_negative_equity() -> None:
    result = indicator(statement(equity="-85000", total_assets="640000"))

    assert result.state == "RISK"
    # Negative equity is always below the ratio threshold too.
    assert codes(result) == ["NEGATIVE_EQUITY", "LOW_EQUITY_RATIO"]
    assert "-85,000 EUR" in result.signals[0].explanation


def test_equity_ratio_below_threshold() -> None:
    result = indicator(statement(equity="79999", total_assets="1000000"))

    assert codes(result) == ["LOW_EQUITY_RATIO"]
    assert result.statement.equity_ratio_percent == 8.0
    assert "below 8 %" in result.explanation


def test_equity_ratio_exactly_at_threshold_is_not_a_sign() -> None:
    result = indicator(statement(equity="80000", total_assets="1000000"))

    assert result.state == "NO_SIGNS"


def test_no_ratio_without_total_assets() -> None:
    result = indicator(statement(equity="0", total_assets="0"))

    assert result.statement.equity_ratio_percent is None
    assert result.state == "NO_SIGNS"


def test_late_filing() -> None:
    result = indicator(statement(filed_at=date(2026, 10, 1)))

    assert codes(result) == ["LATE_FILING"]
    assert "30.09.2026" in result.explanation


def test_filed_on_the_deadline_is_in_time() -> None:
    assert indicator(statement(filed_at=date(2026, 9, 30))).state == "NO_SIGNS"


def test_unknown_filing_date_is_not_late() -> None:
    assert indicator(statement(filed_at=None)).state == "NO_SIGNS"


def test_missing_filing_when_the_next_statement_is_overdue() -> None:
    # 2023 statement: the 2024 one was due by 30.09.2025, and it is now December 2026.
    result = indicator(statement(year=2023, filed_at=date(2024, 6, 1)))

    assert codes(result) == ["MISSING_FILING"]
    assert result.statement.fiscal_year == 2023
    assert "30.09.2025" in result.explanation


def test_next_statement_due_date() -> None:
    # 2024 statement: the 2025 one was due by 30.09.2026, so it is missing now.
    assert codes(indicator(statement(year=2024, filed_at=date(2025, 6, 1)))) == [
        "MISSING_FILING"
    ]
    # 2025 statement: the 2026 one is only due by 30.09.2027.
    assert indicator(statement(year=2025)).state == "NO_SIGNS"


def test_no_statement_is_no_data_never_low_risk() -> None:
    result = indicator(None)

    assert result.state == "NO_DATA"
    assert result.no_data_reason == "no_statement"
    assert result.statement is None
    assert result.signals == []
    assert "not a sign of low risk" in result.explanation


def test_add_months_keeps_the_end_of_the_month() -> None:
    assert add_months(date(2025, 12, 31), 9) == date(2026, 9, 30)
    assert add_months(date(2025, 5, 31), 9) == date(2026, 2, 28)
    assert add_months(date(2023, 5, 31), 9) == date(2024, 2, 29)
    assert add_months(date(2025, 3, 15), 12) == date(2026, 3, 15)


# --- thresholds from settings ----------------------------------------------------


def test_default_thresholds() -> None:
    thresholds = Thresholds.from_env({})
    assert thresholds.equity_ratio_min_percent == Decimal("8")
    assert thresholds.filing_deadline_months == 9


def test_thresholds_are_settings_not_code() -> None:
    thresholds = Thresholds.from_env(
        {
            "FINANCIAL_EQUITY_RATIO_MIN_PERCENT": "30",
            "FINANCIAL_FILING_DEADLINE_MONTHS": "6",
        }
    )
    result = indicator(statement(), thresholds)

    # 25 % is below 30 %, and filed on 30.06.2026 is the last day of 6 months.
    assert codes(result) == ["LOW_EQUITY_RATIO"]
    assert result.thresholds.equity_ratio_min_percent == 30
    assert result.thresholds.filing_deadline_months == 6
    assert result.statement.filing_due_on == date(2026, 6, 30)


@pytest.mark.parametrize(
    "environ",
    [
        {"FINANCIAL_EQUITY_RATIO_MIN_PERCENT": "eight"},
        {"FINANCIAL_EQUITY_RATIO_MIN_PERCENT": "120"},
        {"FINANCIAL_EQUITY_RATIO_MIN_PERCENT": "nan"},
        {"FINANCIAL_FILING_DEADLINE_MONTHS": "9.5"},
        {"FINANCIAL_FILING_DEADLINE_MONTHS": "0"},
    ],
)
def test_wrong_thresholds_stop_the_start(environ: dict[str, str]) -> None:
    with pytest.raises(InvalidThresholds):
        Thresholds.from_env(environ)


# --- data access -----------------------------------------------------------------


def test_source_setting() -> None:
    assert source_setting({}) is None
    assert source_setting({"FINANCIALS_SOURCE": " Fake "}) == "fake"
    assert get_financial_source({}) is None
    assert isinstance(
        get_financial_source({"FINANCIALS_SOURCE": "fake"}), FakeFinancialSource
    )
    with pytest.raises(UnknownSourceSetting):
        source_setting({"FINANCIALS_SOURCE": "fak"})


def test_fake_source_reads_the_newest_sample_statement() -> None:
    source = FakeFinancialSource()

    newest = source.latest_statement("FN 123456a")
    assert newest is not None
    assert newest.fiscal_year == 2025
    assert newest.equity == Decimal("1250000")
    assert source.latest_statement("999999z") is None


def test_fake_source_with_its_own_file(tmp_path: Path) -> None:
    path = tmp_path / "statements.json"
    path.write_text(
        json.dumps(
            {
                "statements": {
                    "1a": [
                        {
                            "fiscal_year": 2024,
                            "balance_sheet_date": "2024-06-30",
                            "equity": "12.50",
                            "total_assets": 100,
                        }
                    ]
                }
            }
        )
    )
    found = FakeFinancialSource(path).latest_statement("FN 1 a")
    assert found.filed_at is None
    assert found.equity == Decimal("12.50")
    assert found.currency == "EUR"


def test_lookup_uses_the_register_number() -> None:
    source = OneStatement(statement())
    result = financial_indicator(
        source, vat_number="ATU12345678", register_number="123456a", now=lambda: NOW
    )
    assert source.asked == ["123456a"]
    assert result.state == "NO_SIGNS"
    assert result.source == "TEST"
    assert result.retrieved_at == NOW


@pytest.mark.parametrize(
    ("vat_number", "register_number", "reason"),
    [
        (None, None, "no_register_number"),
        ("DE123456789", "123456a", "not_austrian"),
    ],
)
def test_no_data_when_no_statement_can_be_looked_up(
    vat_number: str | None, register_number: str | None, reason: str
) -> None:
    source = OneStatement(statement())
    result = financial_indicator(
        source, vat_number=vat_number, register_number=register_number
    )
    assert source.asked == []
    assert result.state == "NO_DATA"
    assert result.no_data_reason == reason


def test_failing_source_is_no_data() -> None:
    result = financial_indicator(
        OneStatement(fail=True), vat_number=None, register_number="123456a"
    )
    assert result.state == "NO_DATA"
    assert result.no_data_reason == "source_failed"


# --- check runs, evidence and report ---------------------------------------------


def run_for(client: TestClient, register_number: str) -> dict:
    partner = client.post(
        "/api/v1/partners", json={"company_register_number": register_number}
    )
    assert partner.status_code == 201, partner.text
    started = client.post(f"/api/v1/partners/{partner.json()['id']}/runs")
    assert started.status_code == 202, started.text
    run = client.get(f"/api/v1/runs/{started.json()['id']}")
    assert run.status_code == 200, run.text
    return run.json()


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    # The filing rules depend on today: keep the sample data's results stable.
    monkeypatch.setattr("app.financials.indicator.utc_now", lambda: NOW)


@pytest.fixture
def fake_financials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FINANCIALS_SOURCE", "fake")
    monkeypatch.delenv("FINANCIAL_EQUITY_RATIO_MIN_PERCENT", raising=False)
    monkeypatch.delenv("FINANCIAL_FILING_DEADLINE_MONTHS", raising=False)


def test_without_a_source_runs_have_no_indicator(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("FINANCIALS_SOURCE", raising=False)
    run = run_for(client, "FN 234567b")

    assert run["financial_indicator"] is None
    record = db.scalar(select(EvidenceRecord).where(EvidenceRecord.run_id == run["id"]))
    assert "financial_indicator" not in json.loads(record.content)


def test_run_shows_the_indicator_with_figures_and_year(
    client: TestClient, fake_financials: None
) -> None:
    run = run_for(client, "FN 234567b")

    found = run["financial_indicator"]
    assert found["state"] == "RISK"
    assert found["fake"] is True
    assert found["source"] == "FAKE"
    assert [s["code"] for s in found["signals"]] == [
        "NEGATIVE_EQUITY",
        "LOW_EQUITY_RATIO",
    ]
    assert found["statement"]["fiscal_year"] == 2025
    assert found["statement"]["equity"] == -85000
    assert found["statement"]["total_assets"] == 640000
    assert found["thresholds"] == {
        "equity_ratio_min_percent": 8.0,
        "filing_deadline_months": 9,
    }


def test_indicator_never_changes_the_overall_result(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("FINANCIALS_SOURCE", raising=False)
    without = run_for(client, "FN 234567b")
    monkeypatch.setenv("FINANCIALS_SOURCE", "fake")
    with_risk = client.post(f"/api/v1/partners/{without['partner_id']}/runs").json()
    with_risk = client.get(f"/api/v1/runs/{with_risk['id']}").json()

    assert with_risk["financial_indicator"]["state"] == "RISK"
    assert with_risk["overall"]["level"] == without["overall"]["level"]
    assert with_risk["status"] == without["status"]
    assert with_risk["sources"] == without["sources"]


def test_partner_without_statement_shows_no_data(
    client: TestClient, fake_financials: None
) -> None:
    found = run_for(client, "FN 111111a")["financial_indicator"]

    assert found["state"] == "NO_DATA"
    assert found["no_data_reason"] == "no_statement"
    assert found["statement"] is None


def test_thresholds_from_settings_reach_the_run(
    client: TestClient, fake_financials: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FINANCIAL_EQUITY_RATIO_MIN_PERCENT", "30")
    found = run_for(client, "FN 123456a")["financial_indicator"]

    # 1,250,000 / 4,800,000 = 26.0 % is below 30 %.
    assert found["state"] == "RISK"
    assert found["statement"]["equity_ratio_percent"] == 26.0
    assert found["thresholds"]["equity_ratio_min_percent"] == 30.0


def test_indicator_is_part_of_the_evidence_record(
    client: TestClient, db: Session, fake_financials: None
) -> None:
    run = run_for(client, "FN 345678c")
    record = db.scalar(select(EvidenceRecord).where(EvidenceRecord.run_id == run["id"]))

    stored = json.loads(record.content)["financial_indicator"]
    assert stored == run["financial_indicator"]
    assert [s["code"] for s in stored["signals"]] == [
        "LOW_EQUITY_RATIO",
        "LATE_FILING",
    ]
    verified = client.get(f"/api/v1/runs/{run['id']}/evidence/verify").json()
    assert verified["valid"] is True


def test_german_answer_translates_the_explanations(
    client: TestClient, fake_financials: None
) -> None:
    run = run_for(client, "FN 111111a")
    german = client.get(
        f"/api/v1/runs/{run['id']}", headers={"Accept-Language": "de"}
    ).json()

    assert german["financial_indicator"]["explanation"].startswith(
        "Für diesen Partner wurde kein Jahresabschluss gefunden."
    )


@pytest.mark.parametrize(
    ("lang", "expected"),
    [
        (
            "en",
            [
                "Financial risk indicator",
                "Signs of financial risk (RISK)",
                "Statement year 2025",
                "Equity -85,000 EUR",
                "Total assets 640,000 EUR",
                "Equity ratio -13.3 %",
                "SAMPLE DATA",
            ],
        ),
        (
            "de",
            [
                "Finanzieller Risikoindikator",
                "Hinweise auf finanzielles Risiko (RISK)",
                "Jahresabschluss 2025",
                "Eigenkapital -85.000 EUR",
                "Bilanzsumme 640.000 EUR",
                "Eigenkapitalquote -13,3 %",
                "BEISPIELDATEN",
            ],
        ),
    ],
)
def test_pdf_report_shows_the_indicator(
    client: TestClient, fake_financials: None, lang: str, expected: list[str]
) -> None:
    run = run_for(client, "FN 234567b")
    text = pdf_text(download(client, run["id"], lang).content)

    for part in expected:
        assert part in text


def test_pdf_report_shows_no_data(client: TestClient, fake_financials: None) -> None:
    run = run_for(client, "FN 111111a")
    text = pdf_text(download(client, run["id"]).content)

    assert "No data (NO_DATA)" in text
    assert "Statement year" not in text


def test_pdf_report_without_indicator_has_no_section(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("FINANCIALS_SOURCE", raising=False)
    run = run_for(client, "FN 234567b")

    assert "Financial risk indicator" not in pdf_text(
        download(client, run["id"]).content
    )


class SlowSource(OneStatement):
    def latest_statement(self, register_number: str) -> FinancialStatement | None:
        import time

        time.sleep(0.5)
        return statement()


def test_late_or_broken_lookup_is_stored_as_no_data() -> None:
    import time

    from app.adapters.base import CheckSubject
    from app.checks.executor import _financial_result, _start_financials

    subject = CheckSubject(vat_number=None, register_number="123456a")
    late = _financial_result(_start_financials(subject, SlowSource), time.monotonic())
    assert late["state"] == "NO_DATA"
    assert late["no_data_reason"] == "source_failed"

    def broken() -> FinancialStatementSource:
        raise RuntimeError("bad setup")

    assert _start_financials(subject, broken) is None
    assert _start_financials(subject, lambda: None) is None
    in_time = _financial_result(
        _start_financials(subject, lambda: OneStatement(statement())),
        time.monotonic() + 5,
    )
    assert in_time["state"] == "NO_SIGNS"
