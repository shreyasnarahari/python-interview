# rejected by: test_nothing_of_the_input_stays
import traceback
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    job: str
    error_type: str
    error: BaseException
    lines: list[str]

    def text(self) -> str:
        return "".join(self.lines)


class Runner:
    def __init__(self) -> None:
        self.failures: list[Failure] = []

    def run[I, O](self, job: Callable[[I], O], payload: I) -> O | None:
        try:
            return job(payload)
        except Exception as error:
            lines = traceback.format_exception(error)
            failure = Failure(job.__name__, type(error).__name__, error.with_traceback(None), lines)
            self.failures.append(failure)
            return None
