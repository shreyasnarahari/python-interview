"""Symptom: a worker needs more memory after every failed job, and never gives it back.

The runner calls jobs with their input, which can be many megabytes. If a job fails, the runner
records the failure and goes on. The record is small: a name, an error, a few lines of text. But
after 50 failures the process holds the input of all 50 jobs. It should:

- return what the job returns, or None if the job raised an Exception. Anything else, such as
  KeyboardInterrupt, goes through to the caller and is not recorded;
- record a Failure for each error, with the name of the job, the name of the error's class, and
  text(): the complete traceback as Python would print it, with all functions, lines and messages,
  and with the errors that caused the last one;
- keep nothing alive once run() has returned: neither the input, nor any other object that the
  failed functions had in their variables. This must not wait for the garbage collector, and it
  holds for every error in the chain;
- not write the values of variables into the text. They may be secret as well as large.

Find out who holds the input. gc.get_referrers(payload) names the direct owner, then ask for the
owner of that one, and so on up to the runner.
"""

import traceback
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    job: str
    error_type: str
    error: BaseException

    def text(self) -> str:
        return "".join(traceback.format_exception(self.error))


class Runner:
    def __init__(self) -> None:
        self.failures: list[Failure] = []

    def run[I, O](self, job: Callable[[I], O], payload: I) -> O | None:
        try:
            return job(payload)
        except Exception as error:
            failure = Failure(job.__name__, type(error).__name__, error)
            self.failures.append(failure)
            return None
