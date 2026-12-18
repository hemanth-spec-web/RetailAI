"""
HTTP Middleware for Retail AI.
Handles Request Correlation ID tracking, structured request logging, and latency metrics.
"""

import time
import uuid
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from app.core.logging import correlation_id_ctx

logger = logging.getLogger("retail_ai.http")


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """
    Extracts or generates an X-Correlation-ID for each incoming HTTP request,
    attaches it to contextvars and request state, and sets it on the outgoing response.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Extract existing correlation ID or generate fresh UUID
        corr_id = request.headers.get("X-Correlation-ID") or request.headers.get("x-correlation-id")
        if not corr_id:
            corr_id = str(uuid.uuid4())

        # Set into context variable for logging
        token = correlation_id_ctx.set(corr_id)
        request.state.correlation_id = corr_id

        t0 = time.perf_counter()
        try:
            response: Response = await call_next(request)
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            response.headers["X-Correlation-ID"] = corr_id

            # Log request completion (suppress noisy static polling if desired)
            path = request.url.path
            if not path.startswith("/health/live"):
                logger.info(
                    f"{request.method} {path} status={response.status_code} duration={duration_ms}ms"
                )

            return response
        except Exception as exc:
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            logger.error(
                f"{request.method} {request.url.path} ERROR: {exc} duration={duration_ms}ms",
                exc_info=True
            )
            raise
        finally:
            correlation_id_ctx.reset(token)
