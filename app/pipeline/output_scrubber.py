"""
Output Scrubber — last node before results reach the user.

Strips any columns that should never be exposed regardless of which table
they came from. Column matching is case-insensitive.

Usage:
    from app.pipeline.output_scrubber import scrub
    safe_rows = scrub(rows)
"""

BLOCKED_COLUMNS: frozenset[str] = frozenset(
    {
        "password",
        "password_hash",
        "hashed_password",
        "ssn",
        "national_id",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "private_key",
        "salt",
        "otp",
        "pin",
        "cvv",
        "card_number",
    }
)


def scrub(rows: list[dict]) -> list[dict]:
    """
    Remove sensitive columns from query results.

    Args:
        rows: List of row dicts as returned by the DB executor.

    Returns:
        New list of dicts with blocked columns removed. Original is not mutated.
    """
    scrubbed = []
    for row in rows:
        clean = {
            k: v
            for k, v in row.items()
            if k.lower() not in BLOCKED_COLUMNS
        }
        scrubbed.append(clean)
    return scrubbed
