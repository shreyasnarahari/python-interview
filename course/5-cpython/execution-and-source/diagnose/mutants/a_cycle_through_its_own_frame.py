# rejected by: test_nothing_of_the_input_stays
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
            last_error = error  # this frame is part of the traceback of the error
            details = traceback.TracebackException.from_exception(last_error)
            failure = Failure(job.__name__, type(error).__name__, details)
            self.failures.append(failure)
            return None
