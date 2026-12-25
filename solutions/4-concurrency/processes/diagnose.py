"""Reference for processes/diagnose.

Two causes, and "fork" hides both. A forked child is a copy of the parent, so it finds the
rates that the parent stored in a global, and it needs no pickling to know the initializer.
With "spawn" and "forkserver", a worker starts from a fresh import of this module:

1. The lambda cannot be pickled, so starting the workers fails.
2. Without the lambda, _RATES is empty in every worker, so each payment raises KeyError.

The change from 3.13 to 3.14 was the default start method on Linux, from "fork" to
"forkserver". Forcing "fork" would hide the problem again, and it is unsafe in a program with
threads.

The repair sends each worker what it needs, once, through an initializer that a worker can
import. Sending the rates with every payment, for example with functools.partial, is simpler and
also right, but it pickles them again for every task.
"""

import multiprocessing
from collections.abc import Iterable, Mapping

_RATES: dict[str, float] = {}


def _use_rates(rates: Mapping[str, float]) -> None:
    """Runs once in each worker."""
    _RATES.clear()
    _RATES.update(rates)


def _convert(payment: tuple[str, float]) -> float:
    currency, amount = payment
    return round(amount * _RATES[currency], 2)


def convert_all(
    payments: Iterable[tuple[str, float]],
    rates: Mapping[str, float],
    *,
    workers: int = 2,
    start_method: str | None = None,
) -> list[float]:
    context = multiprocessing.get_context(start_method)
    with context.Pool(workers, initializer=_use_rates, initargs=(dict(rates),)) as pool:
        return pool.map(_convert, payments)
