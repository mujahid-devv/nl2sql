"""
Dispute Summarizer — turns a CaseFile into a case summary + customer reply draft.

Uses gpt-4o to produce two outputs in a single call:
    - case_summary:    structured internal factual breakdown for CS rep
    - response_draft:  customer-facing reply draft ready to send or edit

Usage:
    from app.dispute.summarizer import summarize_dispute
    summary, draft = summarize_dispute(raw_input, case_file)
"""

import json
from decimal import Decimal
from datetime import datetime
from openai import OpenAI
from langsmith import traceable

from app.dispute.state import CaseFile

_SYSTEM_PROMPT = """\
You are an expert customer service analyst for a logistics and courier company.

You will receive:
1. The original complaint or order ID submitted by the CS rep.
2. The full case data for that order (customer info, delivery attempts, incidents, financials).

You must produce a JSON response with exactly these two keys:
{
  "case_summary": "<string>",
  "response_draft": "<string>"
}

case_summary guidelines:
- Internal document for the CS rep, NOT for the customer
- Cover: order status and timeline, number of delivery attempts, final outcome (delivered/failed/returned), incident reasons if any, COD status and amount, customer's complaint history
- Be factual and concise — bullet-point style, 6-10 points
- Flag anything concerning (e.g. 3 failed attempts, high COD not collected, repeat complainant)

response_draft guidelines:
- Professional, empathetic customer-facing reply
- Acknowledge the issue, explain what happened in plain language, state next steps clearly
- Do NOT mention internal system details, SQL, or database terms
- Keep it under 150 words
- Address the customer by name
- Sign off as "Customer Support Team"

Return ONLY the JSON object. No explanation outside it."""

_MODEL = "gpt-4o"
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _serialize(obj) -> str:
    """JSON-safe serialization for Decimal and datetime types from psycopg2."""
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


@traceable(name="dispute_summarizer", run_type="llm")
def summarize_dispute(
    raw_input: str,
    case_file: CaseFile,
) -> tuple[str, str]:
    """
    Generate a case summary and response draft from a CaseFile.

    Args:
        raw_input:  Original CS rep input (for context).
        case_file:  Complete case data assembled by case_builder.

    Returns:
        Tuple of (case_summary, response_draft).
    """
    client = _get_client()

    case_json = json.dumps(dict(case_file), indent=2, default=_serialize)

    user_message = f"CS Rep input: {raw_input}\n\n" f"Case data:\n{case_json}"

    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )

    raw_json = response.choices[0].message.content or "{}"
    data = json.loads(raw_json)

    return data.get("case_summary", ""), data.get("response_draft", "")
