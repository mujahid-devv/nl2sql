from typing import TypedDict


class CaseFile(TypedDict, total=False):
    order_id: int
    order: dict  # order row
    customer: dict  # customer row
    deliveries: list[dict]  # all delivery rows for this order
    incidents: list[dict]  # all incident rows linked to those deliveries
    financials: dict  # financial row for this order


class DisputeState(TypedDict, total=False):
    # Input
    raw_input: str  # raw text from CS rep (order_id or free text)

    # After extraction
    order_id: int | None  # resolved order_id (None if not found)
    extraction_method: str  # "direct" | "llm_extracted"

    # After case build
    case_file: CaseFile | None

    # After summarizer
    case_summary: str | None
    response_draft: str | None

    # Pipeline control
    status: str  # success | not_found | guard_blocked | extraction_failed | case_build_failed
    error_reason: str | None
