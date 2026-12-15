"""SCRUM-39: minimal structured JSON access log with request correlation ID.

Avoid request bodies, tokens, query strings, IP addresses, and response content.
"""

import json
from contextvars import ContextVar
import logging
import re
import time
import uuid

from fastapi import Request

logger = logging.getLogger("bizpartnercheck.http")
correlation_context = ContextVar("correlation_id", default=None)
_VALID_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


async def request_logging(request: Request, call_next):
    supplied = request.headers.get("x-correlation-id", "")
    correlation_id = supplied if _VALID_ID.fullmatch(supplied) else uuid.uuid4().hex
    token = correlation_context.set(correlation_id)
    started = time.monotonic()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Correlation-ID"] = correlation_id
        return response
    finally:
        route = request.scope.get("route")
        route_path = getattr(route, "path", None) or "unmatched"
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "path": route_path,
                    "status": status_code,
                    "duration_ms": round((time.monotonic() - started) * 1000, 1),
                }
            )
        )
        correlation_context.reset(token)
