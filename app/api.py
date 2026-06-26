"""
FastAPI layer — thin HTTP wrapper around the LangGraph pipelines.

Endpoints:
    GET  /health      — liveness check
    POST /query       — NL-to-SQL analytics pipeline
    POST /dispute     — Customer dispute resolver pipeline
"""

from fastapi import FastAPI

from app.graph import graph
from app.dispute.graph import dispute_graph
from app.models import QueryRequest, QueryResponse, DisputeRequest, DisputeResponse

app = FastAPI(title="NL-to-SQL API", version="1.0.0")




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


# ── Dispute resolver ──────────────────────────────────────────────────────────


@app.post("/dispute", response_model=DisputeResponse)
def dispute(request: DisputeRequest):
    result = dispute_graph.invoke({"raw_input": request.text})

    return DisputeResponse(
        status=result.get("status", "success"),
        order_id=result.get("order_id"),
        case_summary=result.get("case_summary"),
        response_draft=result.get("response_draft"),
        error_reason=result.get("error_reason"),
    )
