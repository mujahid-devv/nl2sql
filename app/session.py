import uuid

_store: dict[str, list[dict]] = {}
MAX_TURNS = 20


def new_session() -> str:
    sid = str(uuid.uuid4())
    _store[sid] = []
    return sid


def get_history(sid: str) -> list[dict] | None:
    return _store.get(sid)


def append_turn(sid: str, question: str, sql: str, answer: str) -> None:
    history = _store.setdefault(sid, [])
    history.append({"question": question, "sql": sql, "answer": answer})
    if len(history) > MAX_TURNS:
        history.pop(0)
