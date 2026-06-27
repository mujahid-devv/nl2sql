"""
SQL Generator — takes a user question and schema context, returns raw SQL.

Sits after the schema retriever and before the SQL validator in the pipeline.
Calls gpt-4o with a tightly constrained system prompt and returns only the
SQL string — no markdown, no explanation.

Usage:
    from app.pipeline.sql_generator import generate_sql
    sql = generate_sql(question, schema_context)
"""

import re
from openai import OpenAI
from langsmith import traceable

_SYSTEM_PROMPT = """\
You are a read-only SQL query generator for a PostgreSQL delivery logistics database.

Rules you must follow without exception:
1. Generate exactly one SELECT statement — nothing else.
2. Do not generate DDL (CREATE, DROP, ALTER, TRUNCATE) or DML (INSERT, UPDATE, DELETE, GRANT).
3. Do not reference system tables (information_schema, pg_catalog, etc.).
4. Do not wrap the SQL in markdown code fences or backticks.
5. Do not include any explanation, commentary, or text outside the SQL.
6. Use only the tables and columns listed in the schema context provided.
7. If the question cannot be answered with a SELECT query, respond with exactly: CANNOT_GENERATE

Return only the raw SQL statement."""

_MODEL = "gpt-4o"

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _strip_markdown(text: str) -> str:
    """Remove markdown code fences LLMs sometimes add despite instructions."""
    text = re.sub(r"^```(?:sql)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text.strip())
    return text.strip()


@traceable(name="sql_generator", run_type="llm")
def generate_sql(
    question: str,
    schema_context: str,
    history: list[dict] | None = None,
) -> str:
    """
    Generate a SQL SELECT statement from a natural language question.

    Args:
        question: The user's natural language query.
        schema_context: Formatted schema string from the schema retriever
                        containing only the relevant table definitions.
        history: Optional list of prior turns [{question, sql, answer}] for
                 multi-turn context. When provided, prior Q→SQL pairs are
                 injected so the model can resolve follow-up references.

    Returns:
        Raw SQL string ready to be passed to the SQL validator.

    Raises:
        ValueError: If the LLM responds with CANNOT_GENERATE, meaning the
                    question cannot be answered with a SELECT query.
    """
    client = _get_client()

    if history:
        turns = "\n".join(
            f'Turn {i + 1}: Q: "{t["question"]}" → SQL: {t["sql"]}'
            for i, t in enumerate(history)
        )
        user_message = (
            f"Schema context:\n{schema_context}\n\n"
            f"Prior conversation turns:\n{turns}\n\n"
            f"Current question: {question}"
        )
    else:
        user_message = f"Schema context:\n{schema_context}\n\nQuestion: {question}"

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
    )

    raw = response.choices[0].message.content or ""
    sql = _strip_markdown(raw)

    if sql.strip().upper() == "CANNOT_GENERATE":
        raise ValueError(
            f"The question cannot be answered with a SELECT query: '{question}'"
        )

    return sql
