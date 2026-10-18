from contextvars import ContextVar

operation_id: ContextVar[str] = ContextVar("operation_id", default="unassigned")
