"""Structured, secret-redacting logging with per-request correlation IDs."""

from __future__ import annotations

import json
import logging
import re
import sys
import uuid
from contextvars import ContextVar
from typing import Any

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")
actor_ctx: ContextVar[str] = ContextVar("actor", default="-")

_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key\"?\s*[:=]\s*\"?)([A-Za-z0-9_\-]{8,})"),
    re.compile(r"(?i)(authorization\"?\s*[:=]\s*\"?)(bearer\s+)?([A-Za-z0-9._\-]{12,})"),
    re.compile(r"(?i)(password\"?\s*[:=]\s*\"?)([^\s\"',}]+)"),
    re.compile(r"(?i)(secret\"?\s*[:=]\s*\"?)([^\s\"',}]+)"),
    re.compile(r"(?i)(mysql\+pymysql://[^:]+:)([^@]+)(@)"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]+"),
]


def redact(text: str) -> str:
    """Remove credentials/tokens before anything reaches a log sink."""
    if not text:
        return text
    out = text
    out = _SECRET_PATTERNS[0].sub(r"\1***REDACTED***", out)
    out = _SECRET_PATTERNS[1].sub(r"\1\2***REDACTED***", out)
    out = _SECRET_PATTERNS[2].sub(r"\1***REDACTED***", out)
    out = _SECRET_PATTERNS[3].sub(r"\1***REDACTED***", out)
    out = _SECRET_PATTERNS[4].sub(r"\1***REDACTED***\3", out)
    out = _SECRET_PATTERNS[5].sub("***REDACTED_API_KEY***", out)
    out = _SECRET_PATTERNS[6].sub("***REDACTED_JWT***", out)
    return out


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
            "correlation_id": correlation_id_ctx.get(),
            "actor": actor_ctx.get(),
        }
        for key in ("event", "case_id", "run_id", "stage", "status", "duration_ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
            # Never ship stack traces to clients; keep a one-line summary in logs.
            payload["exc"] = redact(str(record.exc_info[1]))[:500]
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    for noisy in ("uvicorn.access", "sqlalchemy.engine.Engine"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def new_correlation_id() -> str:
    return uuid.uuid4().hex[:16]


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
