"""
Result Analyzer — interprets SQL query results in plain English.

Takes the user's original question, the executed SQL, and the scrubbed rows,
then asks gpt-4o to explain what the data means in business context.

Usage:
    from app.pipeline.result_analyzer import analyze_results
    analysis = analyze_results(question, sql, rows)
"""

import json
from openai import OpenAI
from langsmith import traceable

_SYSTEM_PROMPT = """\
You are an expert data analyst who interprets SQL query results for a logistics \
and delivery operations database.

The database tracks customers, riders, orders, deliveries, routes, financials, \
and delivery incidents across a courier company.

Your role is to analyze the data returned from a SQL query and provide clear, \
insightful explanations that help operations managers understand:
1. What the data shows in business context
2. Key patterns, trends, or anomalies relevant to delivery operations
3. Actionable insights for business decisions

Guidelines:
- Be clear and concise — 3 to 6 sentences is usually enough
- Focus on the most important business insights from the data
- Highlight unusual patterns, top performers, or concerning trends
- If the result set is large (many rows), summarize the most meaningful patterns rather than listing every row
- If no results were returned, explain what this means in context and suggest what alternative queries might help
- Do not mention SQL, tables, or technical database details — speak in business language only"""

_MODEL = "gpt-4o"
_MAX_ROWS_IN_PROMPT = 50  # cap rows sent to LLM to avoid token bloat

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


@traceable(name="result_analyzer", run_type="llm")
def analyze_results(question: str, sql: str, rows: list[dict]) -> str:
    """
    Generate a natural language analysis of SQL query results.

    Args:
        question: The original user question.
        sql:      The validated SQL that was executed.
        rows:     Scrubbed result rows from the DB.

    Returns:
        A plain-English analysis string.
    """
    client = _get_client()

    # Cap rows sent to the LLM — send a note if truncated
    truncated = len(rows) > _MAX_ROWS_IN_PROMPT
    display_rows = rows[:_MAX_ROWS_IN_PROMPT]
    rows_json = json.dumps(display_rows, indent=2, default=str)

    truncation_note = (
        f"\n\n(Note: only the first {_MAX_ROWS_IN_PROMPT} of {len(rows)} rows are shown above.)"
        if truncated
        else ""
    )

    user_message = (
        f"User question: {question}\n\n"
        f"Query results ({len(rows)} row{'s' if len(rows) != 1 else ''}):\n"
        f"{rows_json}"
        f"{truncation_note}"
    )

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content.strip()
