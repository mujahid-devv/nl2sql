"""
SQL Validator — sits between SQL generation and DB execution.

Takes the LLM-generated SQL string, runs a chain of AST-level structural
checks, injects a LIMIT if missing, and returns the safe SQL.
Raises ValidationError on the first failed check — SQL is never executed.

Usage:
    from app.pipeline.sql_validator import validate_sql
    safe_sql = validate_sql(llm_output)
"""

import sqlglot
import sqlglot.expressions as exp

from app.pipeline.exceptions import ValidationError

# Tables the LLM is allowed to reference
ALLOWED_TABLES: frozenset[str] = frozenset(
    {"customers", "riders", "orders", "routes", "deliveries", "financials", "incidents"}
)

# System/catalog tables that must never be accessed
FORBIDDEN_SOURCES: frozenset[str] = frozenset(
    {
        "information_schema",
        "pg_catalog",
        "pg_tables",
        "pg_class",
        "pg_namespace",
        "pg_attribute",
        "pg_type",
        "pg_stat_user_tables",
    }
)

# DDL/DML keywords for belt-and-suspenders string-level check
_FORBIDDEN_KEYWORDS: tuple[str, ...] = (
    "drop",
    "delete",
    "insert",
    "update",
    "create",
    "alter",
    "truncate",
    "grant",
    "revoke",
    "exec",
    "execute",
    "call",
)

DEFAULT_LIMIT = 100


def validate_sql(sql: str) -> str:
    """
    Validate LLM-generated SQL through a chain of structural checks.

    Checks (in order):
        1. Single statement only
        2. Root statement must be SELECT
        3. No system/catalog table references
        4. All table references must be in ALLOWED_TABLES
        5. Belt-and-suspenders DDL/DML keyword scan
        6. Inject LIMIT if not present

    Args:
        sql: Raw SQL string produced by the LLM.

    Returns:
        Validated (and LIMIT-injected) SQL string.

    Raises:
        ValidationError: On the first failed check, with a human-readable reason.
    """
    sql = sql.strip().rstrip(";")

    # ── Check 1: single statement ─────────────────────────────────────────────
    statements = sqlglot.parse(sql, dialect="postgres")
    if len(statements) != 1:
        raise ValidationError(
            f"Only a single SQL statement is allowed. Got {len(statements)} statements."
        )

    statement = statements[0]

    # ── Check 2: must be SELECT ───────────────────────────────────────────────
    if not isinstance(statement, exp.Select):
        stmt_type = type(statement).__name__.upper()
        raise ValidationError(
            f"Only SELECT statements are allowed. Got: {stmt_type}."
        )

    # ── Check 3: no system/catalog sources ───────────────────────────────────
    for table in statement.find_all(exp.Table):
        db = (table.db or "").lower()
        tbl = (table.name or "").lower()

        if db in FORBIDDEN_SOURCES or tbl in FORBIDDEN_SOURCES:
            raise ValidationError(
                f"Access to system table '{db or tbl}' is forbidden."
            )

    # ── Check 4: table allowlist ──────────────────────────────────────────────
    for table in statement.find_all(exp.Table):
        tbl = (table.name or "").lower()
        if tbl and tbl not in ALLOWED_TABLES:
            raise ValidationError(
                f"Table '{tbl}' is not in the allowed table list."
            )

    # ── Check 5: belt-and-suspenders keyword scan ─────────────────────────────
    sql_lower = sql.lower()
    for keyword in _FORBIDDEN_KEYWORDS:
        # Match as whole word to avoid false positives (e.g. "created_at" contains "create")
        import re
        if re.search(rf"\b{keyword}\b", sql_lower):
            raise ValidationError(
                f"Forbidden keyword detected in SQL: '{keyword}'."
            )

    # ── Check 6: inject LIMIT if missing ─────────────────────────────────────
    if statement.args.get("limit") is None:
        statement = statement.limit(DEFAULT_LIMIT)

    return statement.sql(dialect="postgres")
