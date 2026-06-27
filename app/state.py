from typing import TypedDict


class PipelineState(TypedDict, total=False):
    question: str  # raw user input — required to start the graph
    conversation_history: list[dict]  # prior turns: [{question, sql, answer}, ...]
    schema_context: str  # output of schema retriever
    generated_sql: str  # output of sql generator
    validated_sql: str  # output of sql validator
    results: list[dict]  # raw rows from db executor
    scrubbed_results: list[dict]  # output of output scrubber
    analysis: str  # natural language analysis from result_analyzer node
    status: str  # success | guard_blocked | validation_failed | execution_failed
    error_reason: str | None
