"""
Audit Logger — append-only JSONL audit trail for every query attempt.

Called by the LangGraph graph node after each pipeline run (success or failure).
Writes one JSON line per entry to app/audit/audit.log.

Usage:
    from app.audit.logger import log_query
    log_query(
        user_input="show total orders last month",
        generated_sql="SELECT COUNT(*) FROM orders ...",
        status="success",
        row_count=1,
    )
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Literal

_LOG_PATH = os.path.join(os.path.dirname(__file__), "audit.log")

# Dedicated logger — writes raw JSON lines, no default formatting
_logger = logging.getLogger("audit")
_logger.setLevel(logging.INFO)
_logger.propagate = False  # don't bubble up to root logger

if not _logger.handlers:
    _handler = logging.FileHandler(_LOG_PATH, encoding="utf-8")
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)

Status = Literal["success", "guard_blocked", "validation_failed", "execution_failed"]


def log_query(
    user_input: str,
    status: Status,
    generated_sql: str | None = None,
    error_reason: str | None = None,
    row_count: int = 0,
) -> None:
    """
    Write a structured audit entry for a pipeline run.

    Args:
        user_input:    The raw user question that entered the pipeline.
        status:        Outcome of the pipeline run.
        generated_sql: SQL produced by the generator (None if blocked before generation).
        error_reason:  Human-readable failure reason (None on success).
        row_count:     Number of rows returned to the user (0 on failure).
    """
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_input": user_input,
        "generated_sql": generated_sql,
        "status": status,
        "error_reason": error_reason,
        "row_count": row_count,
    }
    _logger.info(json.dumps(entry))
