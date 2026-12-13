# Source Monitoring (SCRUM-39)

## Source status
- HEALTHY: recent successful source checks.
- DEGRADED: source errors, including repeated failures.
- STALE: BMF imported data older than 24 hours or unavailable.
- UNKNOWN: no usable observations.
- OK, FINDING and REVIEW count as successes.
- ERROR counts as a failure.
- NOT_APPLICABLE is ignored for success and failure counting.

## Logging
- JSON logs include timestamp, level, logger and correlation ID.
- HTTP logs include method, route template, response status and duration.
- Check execution logs include the check run ID as correlation ID.
- Request bodies, authorization tokens, query strings, response bodies and client IP addresses are not logged.
- LOG_LEVEL controls the minimum logging level.
- Uvicorn access logging is disabled to avoid exposing client IPs.

## Alerts
- Monitoring checks run every 10 minutes after an initial 60-second delay.
- An alert is raised for three consecutive failures or stale BMF imports.
- Email delivery uses MONITORING_ALERT_EMAIL, SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER, SMTP_PASSWORD and SMTP_STARTTLS.
- MONITORING_ALERTS_ENABLED=0 disables the alert scheduler.
- Alert state is in memory. Restarting or using multiple workers may send duplicate alerts.

## Health endpoints
- /health is the liveness endpoint and confirms that the application process responds.
- /ready checks database connectivity with SELECT 1 and returns HTTP 503 when the database is unavailable.
