"""
Structured, Security-Safe Logging System for Retail AI.
Formats logs with timestamps, module names, log levels, and request correlation IDs,
while automatically masking passwords, Bearer tokens, RTSP credentials, and API keys.
"""

import logging
import json
import sys
from datetime import datetime, timezone
from typing import Optional
from contextvars import ContextVar
from app.core.encryption import mask_secret_tokens

# ContextVar to store the current request's correlation ID across async tasks
correlation_id_ctx: ContextVar[Optional[str]] = ContextVar("correlation_id_ctx", default=None)


class SafeStructuredFormatter(logging.Formatter):
    """
    JSON / Structured log formatter that guarantees no secret leakage.
    Appends correlation_id, timestamp, level, logger name, and sanitized message.
    """

    def format(self, record: logging.LogRecord) -> str:
        corr_id = correlation_id_ctx.get() or getattr(record, "correlation_id", None) or "system"
        
        # Get standard formatted message
        raw_msg = record.getMessage()
        safe_msg = mask_secret_tokens(raw_msg)
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "correlation_id": corr_id,
            "module": record.name,
            "message": safe_msg
        }

        if record.exc_info:
            log_entry["exception"] = mask_secret_tokens(self.formatException(record.exc_info))

        # Check if production JSON format or readable developer format
        from app.core.config import settings
        if settings.ENVIRONMENT.lower() == "production":
            return json.dumps(log_entry)
        else:
            ts = log_entry["timestamp"][:19]
            return f"[{ts}] [{log_entry['level']}] [{corr_id}] [{record.name}] {safe_msg}"


def setup_logging():
    """Initializes the root logger with the safe structured formatter and configured log level."""
    from app.core.config import settings
    
    log_level_name = getattr(settings, "LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid duplicate handlers on reloads
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(SafeStructuredFormatter())
        root_logger.addHandler(handler)
    else:
        for handler in root_logger.handlers:
            handler.setFormatter(SafeStructuredFormatter())
            handler.setLevel(log_level)
