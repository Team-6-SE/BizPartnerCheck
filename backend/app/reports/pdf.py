"""PDF proof report of a check run, in German or English (S6.3).

The PDF is made only from the stored evidence record (S6.1), so it always shows
exactly what was saved. Texts from the record (explanations, summary) are printed as
they are stored; only the headings and status words are translated, and times and the
person who started the check are written for people.
"""

from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

from fpdf import FPDF

from app.checks.overall import DISCLAIMER
from app.i18n import translate

Language = Literal["de", "en"]

# DejaVu Sans can print umlauts and names from every EU country (licence in fonts/).
FONTS = Path(__file__).parent / "fonts"

TEXTS = {
    "en": {
        "title": "Check report",
        "subtitle": "Proof of a BizPartnerCheck check run. All times in UTC.",
        "record": "Record",
        "record_id": "Record ID",
        "run_id": "Check run ID",
        "recorded_at": "Recorded at",
        "started_at": "Started at",
        "finished_at": "Finished at",
        "started_by": "Started by",
        "run_status": "Run status",
        "partner": "Partner",
        "company_name": "Company name",
        "vat_number": "VAT number",
        "register_number": "Company register no.",
        "requester": "Our VAT number",
        "overall": "Overall result",
        "level": "Level",
        "summary": "Explanation",
        "results": "Results",
        "status": "Status",
        "retrieved_at": "Retrieved at",
        "list_version": "List as of",
        "explanation": "Explanation",
        "required": "Required licences",
        "person_warnings": "Possible person matches - review required",
        "financial": "Financial risk indicator",
        "financial_info": ("Information only. It does not change the overall result."),
        "indicator": "Indicator",
        "statement_year": "Statement year",
        "balance_sheet_date": "Balance sheet date",
        "filed_at": "Filed on",
        "filing_due_on": "Filing deadline",
        "equity": "Equity",
        "total_assets": "Total assets",
        "equity_ratio": "Equity ratio",
        "thresholds": "Thresholds",
        "thresholds_text": "equity ratio at least {ratio}, filed within {months} months",
        "data_source": "Data source",
        "fake_data": "SAMPLE DATA, not real figures",
        "integrity": "Integrity",
        "hash": "SHA-256 hash of the record",
        "hash_note": "Check it with GET /api/v1/runs/{run_id}/evidence/verify.",
        "notes": "Notes and decisions",
        "notes_info": (
            "Added after the check. Notes are not part of the record and its hash."
        ),
        "disclaimer": "Disclaimer",
        "user": "User",
        "page": "Page",
    },
    "de": {
        "title": "Prüfbericht",
        "subtitle": "Nachweis eines BizPartnerCheck-Prüflaufs. Alle Zeiten in UTC.",
        "record": "Datensatz",
        "record_id": "Nachweis-ID",
        "run_id": "Prüflauf-ID",
        "recorded_at": "Gespeichert am",
        "started_at": "Gestartet am",
        "finished_at": "Beendet am",
        "started_by": "Gestartet von",
        "run_status": "Status des Prüflaufs",
        "partner": "Partner",
        "company_name": "Firmenname",
        "vat_number": "UID-Nummer",
        "register_number": "Firmenbuchnummer",
        "requester": "Eigene UID-Nummer",
        "overall": "Gesamtergebnis",
        "level": "Ampel",
        "summary": "Begründung (Englisch)",
        "results": "Ergebnisse",
        "status": "Status",
        "retrieved_at": "Abgefragt am",
        "list_version": "Listenstand",
        "explanation": "Erläuterung (Englisch)",
        "required": "Erforderliche Gewerbeberechtigungen",
        "person_warnings": "Mögliche Personenübereinstimmungen – Prüfung erforderlich",
        "financial": "Finanzieller Risikoindikator",
        "financial_info": ("Nur zur Information. Er ändert das Gesamtergebnis nicht."),
        "indicator": "Indikator",
        "statement_year": "Jahresabschluss",
        "balance_sheet_date": "Bilanzstichtag",
        "filed_at": "Eingereicht am",
        "filing_due_on": "Einreichfrist",
        "equity": "Eigenkapital",
        "total_assets": "Bilanzsumme",
        "equity_ratio": "Eigenkapitalquote",
        "thresholds": "Schwellenwerte",
        "thresholds_text": (
            "Eigenkapitalquote mindestens {ratio}, Einreichung binnen {months} Monaten"
        ),
        "data_source": "Datenquelle",
        "fake_data": "BEISPIELDATEN, keine echten Zahlen",
        "integrity": "Integrität",
        "hash": "SHA-256-Hash des Datensatzes",
        "hash_note": "Prüfen mit GET /api/v1/runs/{run_id}/evidence/verify.",
        "notes": "Notizen und Entscheidungen",
        "notes_info": (
            "Nach der Prüfung ergänzt. Notizen sind nicht Teil des Datensatzes "
            "und seines Hashs."
        ),
        "disclaimer": "Haftungsausschluss",
        "user": "Benutzer",
        "page": "Seite",
    },
}

STATUS_DE = {
    "FINDING": "Befund",
    "REVIEW": "Bitte prüfen",
    "NOT_APPLICABLE": "Nicht anwendbar",
    "ERROR": "Fehler",
    "complete": "vollständig",
    "incomplete": "unvollständig",
}
LEVEL_DE = {"GREEN": "Grün", "YELLOW": "Gelb", "RED": "Rot"}
# Decisions on a check (S6.4); None is a plain note.
DECISION = {
    "en": {
        "APPROVED": "Approved",
        "REJECTED": "Rejected",
        "ON_HOLD": "On hold",
        None: "Note",
    },
    "de": {
        "APPROVED": "Freigegeben",
        "REJECTED": "Abgelehnt",
        "ON_HOLD": "Zurückgestellt",
        None: "Notiz",
    },
}
# Financial risk indicator (S8.2).
FINANCIAL_STATE = {
    "en": {
        "RISK": "Signs of financial risk",
        "NO_SIGNS": "No signs of financial risk",
        "NO_DATA": "No data",
    },
    "de": {
        "RISK": "Hinweise auf finanzielles Risiko",
        "NO_SIGNS": "Keine Hinweise auf finanzielles Risiko",
        "NO_DATA": "Keine Daten",
    },
}
# Required licences (S4.7): held / missing / unknown.
LICENCE_STATE = {
    "en": {"held": "held", "missing": "MISSING", "unknown": "unknown"},
    "de": {"held": "vorhanden", "missing": "FEHLT", "unknown": "unbekannt"},
}

# T9.4.3: one disclaimer everywhere. The German text is the shared translation (app/i18n/de.py),
# the same as in the API's German answers and in the web app.
DISCLAIMER_DE = translate(DISCLAIMER, "de")


def status_word(status: str, language: Language) -> str:
    """German: 'Befund (FINDING)', so the stored code is still there. English: as stored."""
    if language == "de" and status in STATUS_DE:
        return f"{STATUS_DE[status]} ({status})"
    return status


def level_word(level: str, language: Language) -> str:
    if language == "de" and level in LEVEL_DE:
        return f"{LEVEL_DE[level]} ({level})"
    return level


MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]


def time_text(value: str | None, language: Language) -> str | None:
    """'2026-11-28T18:00:04.000000Z' -> '28.11.2026, 18:00 UTC' / '28 Nov 2026, 18:00 UTC'.

    The record stores times in UTC, so they are shown in UTC too (no time zone guess).
    """
    if not value:
        return None
    time = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if language == "de":
        return f"{time:%d.%m.%Y, %H:%M} UTC"
    return f"{time.day} {MONTHS[time.month - 1]} {time.year}, {time:%H:%M} UTC"


def person_text(started_by: dict[str, Any], language: Language) -> str:
    """'Anna Muster (anna@example.com)'; the user ID only if neither is known."""
    name, email = started_by.get("name"), started_by.get("email")
    if name and email:
        return f"{name} ({email})"
    if name or email:
        return name or email
    return f"{TEXTS[language]['user']} {started_by.get('id')}"


class Report(FPDF):
    def __init__(self, language: Language) -> None:
        super().__init__(format="A4")
        self.texts = TEXTS[language]
        self.add_font("DejaVu", "", str(FONTS / "DejaVuSans.ttf"))
        self.add_font("DejaVu", "B", str(FONTS / "DejaVuSans-Bold.ttf"))
        self.set_margins(18, 18, 18)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("DejaVu", "", 7)
        self.cell(0, 4, f"{self.texts['page']} {self.page_no()}/{{nb}}", align="C")

    def heading(self, key: str) -> None:
        self.ln(3)
        self.set_font("DejaVu", "B", 11)
        self.cell(0, 7, self.texts[key], new_x="LMARGIN", new_y="NEXT")

    def row(self, key: str, value: Any) -> None:
        self.set_font("DejaVu", "B", 9)
        self.cell(46, 5, self.texts[key])
        self.set_font("DejaVu", "", 9)
        text = "—" if value is None or value == "" else str(value)
        self.multi_cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")


def date_text(value: str | None, language: Language) -> str | None:
    """'2025-12-31' -> '31.12.2025' / '31 Dec 2025'."""
    if not value:
        return None
    day = date.fromisoformat(value)
    if language == "de":
        return f"{day:%d.%m.%Y}"
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def amount_text(value: float, currency: str, language: Language) -> str:
    """1250000 -> '1,250,000 EUR' / '1.250.000 EUR'."""
    text = f"{value:,.0f}"
    if language == "de":
        text = text.replace(",", ".")
    return f"{text} {currency}"


def percent_text(value: float | None, language: Language) -> str | None:
    if value is None:
        return None
    text = f"{value:.1f}"
    return f"{text.replace('.', ',') if language == 'de' else text} %"


def financial_section(
    pdf: "Report", indicator: dict[str, Any], language: Language
) -> None:
    """The financial risk indicator as stored in the record (S8.2)."""
    texts = pdf.texts
    pdf.heading("financial")
    pdf.set_font("DejaVu", "", 8)
    pdf.multi_cell(0, 4.6, texts["financial_info"], new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    state = indicator["state"]
    pdf.row("indicator", f"{FINANCIAL_STATE[language].get(state, state)} ({state})")
    statement = indicator.get("statement")
    if statement:
        currency = statement["currency"]
        pdf.row("statement_year", statement["fiscal_year"])
        pdf.row(
            "balance_sheet_date",
            date_text(statement["balance_sheet_date"], language),
        )
        pdf.row("filed_at", date_text(statement.get("filed_at"), language))
        pdf.row("filing_due_on", date_text(statement["filing_due_on"], language))
        pdf.row("equity", amount_text(statement["equity"], currency, language))
        pdf.row(
            "total_assets", amount_text(statement["total_assets"], currency, language)
        )
        pdf.row(
            "equity_ratio", percent_text(statement["equity_ratio_percent"], language)
        )
    thresholds = indicator["thresholds"]
    pdf.row(
        "thresholds",
        texts["thresholds_text"].format(
            ratio=percent_text(thresholds["equity_ratio_min_percent"], language),
            months=thresholds["filing_deadline_months"],
        ),
    )
    source = indicator["source"]
    pdf.row(
        "data_source",
        f"{source} ({texts['fake_data']})" if indicator["fake"] else source,
    )
    pdf.row("explanation", indicator["explanation"])


def note_heading(note: dict[str, Any], language: Language) -> str:
    """'Approved · 28 Nov 2026, 18:00 UTC · Anna Muster (anna@example.com)'."""
    decision = DECISION[language].get(note.get("decision"), note.get("decision"))
    author = person_text(note["author"], language)
    return f"{decision} · {time_text(note['created_at'], language)} · {author}"


def render_report(
    content: dict[str, Any],
    content_hash: str,
    language: Language,
    notes: list[dict[str, Any]] | None = None,
) -> bytes:
    """The PDF of one evidence record (its content and the stored hash).

    notes (S6.4) are printed in their own section, marked as not part of the record:
    each with decision, text, author ({"id", "name", "email"}) and created_at (UTC).
    """
    pdf = Report(language)
    texts = pdf.texts
    pdf.add_page()

    pdf.set_font("DejaVu", "B", 18)
    pdf.cell(0, 10, texts["title"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("DejaVu", "", 9)
    pdf.cell(0, 5, texts["subtitle"], new_x="LMARGIN", new_y="NEXT")

    pdf.heading("record")
    pdf.row("record_id", content["record_id"])
    pdf.row("run_id", content["run_id"])
    pdf.row("recorded_at", time_text(content["recorded_at"], language))
    pdf.row("started_at", time_text(content["started_at"], language))
    pdf.row("finished_at", time_text(content["finished_at"], language))
    pdf.row("started_by", person_text(content["started_by"], language))
    pdf.row("run_status", status_word(content["status"], language))

    inputs = content["inputs"]
    pdf.heading("partner")
    pdf.row("company_name", inputs["company_name"])
    pdf.row("vat_number", inputs["vat_number"])
    pdf.row("register_number", inputs["company_register_number"])
    pdf.row("requester", inputs["requester_vat_number"])

    overall = content["overall"]
    pdf.heading("overall")
    pdf.row("level", level_word(overall["level"], language))
    pdf.row("summary", overall["summary"])

    pdf.heading("results")
    for result in content["results"]:
        pdf.set_font("DejaVu", "B", 10)
        pdf.cell(0, 6, result["source"], new_x="LMARGIN", new_y="NEXT")
        pdf.row("status", status_word(result["status"], language))
        pdf.row("retrieved_at", time_text(result["retrieved_at"], language))
        if result["list_version"]:
            pdf.row("list_version", time_text(result["list_version"], language))
        pdf.row("explanation", result["explanation"])
        pdf.ln(1)

    warnings = content.get("person_warnings") or []
    if warnings:
        pdf.heading("person_warnings")
        for warning in warnings:
            pdf.set_font("DejaVu", "", 9)
            pdf.multi_cell(
                0,
                5,
                f"{warning['person']} - {warning['role']} - {warning['source']} "
                f"({('Prüfung erforderlich' if language == 'de' else 'Needs review') if warning['status'] == 'needs_review' else warning['status']}): "
                f"{('Möglicher BMF-Namensabgleich. Identität nicht bestätigt.' if language == 'de' and warning['reason'] == 'Possible BMF name match. Identity not confirmed.' else warning['reason'])}",
                new_x="LMARGIN",
                new_y="NEXT",
            )
            company = warning.get("fake_company") or {}
            for k, label in (
                ("name", "BMF-Eintrag" if language == "de" else "BMF entry"),
                ("address", "Adresse" if language == "de" else "Address"),
                (
                    "decision_date",
                    "Bescheiddatum" if language == "de" else "Decision date",
                ),
            ):
                if company.get(k):
                    pdf.multi_cell(
                        0, 5, f"{label}: {company[k]}", new_x="LMARGIN", new_y="NEXT"
                    )
            pdf.ln(1)

    required = content.get("required_licences") or []
    if required:
        pdf.heading("required")
        for item in required:
            # Name and result on their own lines: long trade names do not fit a column.
            pdf.set_font("DejaVu", "B", 9)
            pdf.multi_cell(0, 5, item["name"], new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("DejaVu", "", 9)
            state = LICENCE_STATE[language].get(item["state"], item["state"])
            pdf.multi_cell(
                0, 5, f"{state}: {item['explanation']}", new_x="LMARGIN", new_y="NEXT"
            )
            pdf.ln(1)

    indicator = content.get("financial_indicator")
    if indicator:
        financial_section(pdf, indicator, language)

    if notes:
        pdf.heading("notes")
        pdf.set_font("DejaVu", "", 8)
        pdf.multi_cell(0, 4.6, texts["notes_info"], new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
        for note in notes:
            pdf.set_font("DejaVu", "B", 9)
            pdf.multi_cell(
                0, 5, note_heading(note, language), new_x="LMARGIN", new_y="NEXT"
            )
            if note.get("text"):
                pdf.set_font("DejaVu", "", 9)
                pdf.multi_cell(0, 5, note["text"], new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

    pdf.heading("integrity")
    pdf.set_font("DejaVu", "", 8.5)
    pdf.cell(0, 5, texts["hash"], new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, content_hash, new_x="LMARGIN", new_y="NEXT")
    pdf.cell(
        0,
        5,
        texts["hash_note"].format(run_id=content["run_id"]),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.heading("disclaimer")
    pdf.set_font("DejaVu", "", 9)
    disclaimer = overall["disclaimer"]
    if language == "de" and disclaimer == DISCLAIMER:
        # German translation first, then the stored English text.
        pdf.multi_cell(0, 4.6, DISCLAIMER_DE, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    pdf.multi_cell(0, 4.6, disclaimer, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
