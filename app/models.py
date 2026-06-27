from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    conversation_id: str | None = None


class QueryResponse(BaseModel):
    status: str
    rows: list[dict]
    row_count: int
    sql: str | None = None
    analysis: str | None = None
    error_reason: str | None = None
    conversation_id: str


class DisputeRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Order ID, '#NNN', or free-text complaint from a CS rep.",
    )


class DisputeResponse(BaseModel):
    status: str
    order_id: int | None = None
    case_summary: str | None = None
    response_draft: str | None = None
    error_reason: str | None = None
