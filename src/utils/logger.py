"""Structured logging for the portfolio agent."""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone


class StructuredFormatter(logging.Formatter):
    """JSON structured log formatter."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = str(record.exc_info[1])
        if hasattr(record, "extra_data"):
            log_entry["data"] = record.extra_data
        return json.dumps(log_entry, default=str)


def get_logger(name: str) -> logging.Logger:
    """Create a structured logger."""
    logger = logging.getLogger(f"portfolio.{name}")

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        level = os.environ.get("LOG_LEVEL", "INFO").upper()
        handler.setLevel(getattr(logging, level, logging.INFO))

        use_json = os.environ.get("LOG_FORMAT", "text") == "json"
        if use_json:
            handler.setFormatter(StructuredFormatter())
        else:
            handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s [%(name)s] %(levelname)s: %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                )
            )
        logger.addHandler(handler)
        logger.setLevel(getattr(logging, level, logging.INFO))

    return logger
