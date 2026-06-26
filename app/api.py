"""
FastAPI layer — thin HTTP wrapper around the LangGraph pipeline.

Endpoints:
    GET  /health      — liveness check
    POST /query       — run a natural language question through the pipeline
"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.graph import graph

app = FastAPI(title="NL-to-SQL API", version="1.0.0")


# ── Request / Response models ─────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


class QueryResponse(BaseModel):
    status: str
    rows: list[dict]
    row_count: int
    analysis: str | None = None
    error_reason: str | None = None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):
    result = graph.invoke({"question": request.question})

    return QueryResponse(
        status=result.get("status", "success"),
        rows=result.get("scrubbed_results", []),
        row_count=len(result.get("scrubbed_results", [])),
        analysis=result.get("analysis"),
        error_reason=result.get("error_reason"),
    )
