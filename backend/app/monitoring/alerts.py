"""SCRUM-39: opt-in e-mail alerts for repeated failures or stale imported data."""

import asyncio
import contextlib
import logging
import os
import smtplib
from collections.abc import AsyncIterator
from email.message import EmailMessage

from starlette.concurrency import run_in_threadpool

from app.db.session import SessionLocal
from app.monitoring.router import load_source_health

logger = logging.getLogger(__name__)


def send_alert_email(subject: str, message: str) -> bool:
    recipient = os.environ.get("MONITORING_ALERT_EMAIL", "").strip()
    host = os.environ.get("SMTP_HOST", "").strip()
    sender = os.environ.get("SMTP_FROM", "").strip()
    if not (recipient and host and sender):
        return False
    mail = EmailMessage()
    mail["From"] = sender
    mail["To"] = recipient
    mail["Subject"] = subject
    mail.set_content(message)
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=15) as smtp:
        if os.environ.get("SMTP_STARTTLS", "true").lower() in {"1", "true", "yes"}:
            smtp.starttls()
        username = os.environ.get("SMTP_USER")
        password = os.environ.get("SMTP_PASSWORD")
        if username and password:
            smtp.login(username, password)
        smtp.send_message(mail)
    return True


def check_alerts(previous: frozenset[str]) -> frozenset[str]:
    with SessionLocal() as db:
        health = load_source_health(db)
    issues = frozenset(
        f"{item.source}:{item.status}"
        for item in health.sources
        if (item.source == "BMF" and item.status == "stale")
        or item.consecutive_failures >= 3
    )
    new_issues = issues - previous
    if new_issues:
        logger.warning("Source monitoring alerts: %s", ", ".join(sorted(new_issues)))
        sent = send_alert_email(
            "BizPartnerCheck: data source alert",
            "The following data sources need attention:\n"
            + "\n".join(sorted(new_issues)),
        )
        if not sent:
            logger.warning(
                "Monitoring email not configured (MONITORING_ALERT_EMAIL, SMTP_HOST, SMTP_FROM)"
            )
    return issues


async def _alert_loop() -> None:
    # Wait until startup has completed and data migrations have been applied.
    await asyncio.sleep(60)
    previous: frozenset[str] = frozenset()
    while True:
        try:
            previous = await run_in_threadpool(check_alerts, previous)
        except Exception:
            logger.exception("Source monitoring alert check failed")
        await asyncio.sleep(600)


@contextlib.asynccontextmanager
async def source_alert_schedule() -> AsyncIterator[None]:
    enabled = os.environ.get("MONITORING_ALERTS_ENABLED", "1") == "1"
    task = asyncio.create_task(_alert_loop()) if enabled else None
    try:
        yield
    finally:
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
