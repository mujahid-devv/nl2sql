class ValidationError(Exception):
    """Raised when generated SQL fails any validation check before execution."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class GuardError(Exception):
    """Raised when user input is rejected by the input guard before reaching the LLM."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class ExecutionError(Exception):
    """Raised when the DB executor fails to run a validated SQL query."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)
