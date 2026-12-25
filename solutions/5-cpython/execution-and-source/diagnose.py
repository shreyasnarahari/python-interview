"""Reference for execution-and-source/diagnose.

Cause: an exception refers to its traceback, the traceback to every frame between the "raise" and
the "except", and each frame to its local variables. So whoever keeps an exception keeps the
arguments and variables of all functions that it went through. The same holds for the exceptions
in __cause__ and __context__, which have tracebacks of their own.

Repair: turn the exception into text, or into a TracebackException, while it is being handled. That
object has file names, line numbers and messages, but no frames.

Rejected alternatives: error.with_traceback(None) clears one traceback of the chain, and changes an
exception that somebody else may still use. traceback.clear_frames() empties the frames of one
traceback, but not the exception, whose arguments may hold the data as well. gc.collect() cannot
help, because nothing here is unreachable.
"""

import traceback
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    job: str
    error_type: str
    details: traceback.TracebackException

    def text(self) -> str:
        return "".join(self.details.format())


class Runner:
    def __init__(self) -> None:
        self.failures: list[Failure] = []

    def run[I, O](self, job: Callable[[I], O], payload: I) -> O | None:
        try:
            return job(payload)
        except Exception as error:
            details = traceback.TracebackException.from_exception(error)
            failure = Failure(job.__name__, type(error).__name__, details)
            self.failures.append(failure)
            return None
