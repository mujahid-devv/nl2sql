"""
Identifier Extractor — resolves user input to an order_id.

Fast path: bare integer or "#NNN" → used directly.
LLM path: free text → gpt-4o-mini extracts the order_id if present.
If no order_id can be found, returns None so the graph can prompt the user.

Usage:
    from app.dispute.identifier_extractor import extract_identifier
    order_id, method = extract_identifier("my order 42 never arrived")
"""

import re
import json
from openai import OpenAI
from langsmith import traceable

_EXTRACTOR_SYSTEM_PROMPT = """\
You are a customer service assistant. Your only job is to extract an order ID number \
from the text provided.

Return in this exact JSON format (no other text):
{"order_id": <integer or null>}

Rules:
- If the text contains a number that looks like an order ID (e.g. "order 42", "#42", \
"order number 42", "reference 42"), extract it as order_id.
- If no order ID number is present, return {"order_id": null}.
- Return ONLY the JSON object. No explanation."""

_MODEL = "gpt-4o-mini"
_client: OpenAI | None = None

# Regex: bare integer or #NNN (the whole input is just a number)
_DIRECT_ID_RE = re.compile(r"^\s*#?(\d+)\s*$")


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


@traceable(name="identifier_extractor", run_type="llm")
def extract_identifier(raw_input: str) -> tuple[int | None, str]:
    """
    Resolve raw user input to an order_id.

    Args:
        raw_input: Raw string from the CS rep.

    Returns:
        Tuple of (order_id | None, extraction_method)
        - extraction_method: "direct" | "llm_extracted" | "not_found"
    """
    # Fast path — bare integer or #NNN
    match = _DIRECT_ID_RE.match(raw_input.strip())
    if match:
        return int(match.group(1)), "direct"

    # LLM extraction path
    client = _get_client()
    response = client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": _EXTRACTOR_SYSTEM_PROMPT},
            {"role": "user", "content": raw_input},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    data = json.loads(response.choices[0].message.content or "{}")
    order_id = data.get("order_id")

    if order_id is not None:
        return int(order_id), "llm_extracted"

    return None, "not_found"
