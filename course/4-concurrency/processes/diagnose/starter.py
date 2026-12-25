"""Symptom: it worked for years. It never worked on a Mac, and since the server moved to
Python 3.14, every call fails there too.

convert_all() converts amounts in worker processes. It should:

- return the converted amounts in the order of the input, for every start method that the
  platform has. None means the default one;
- use the rates of this call, even if an earlier call used others;
- start its workers with the start method that the caller asked for;
- raise KeyError for a currency without a rate;
- need no "with" or cleanup by the caller.

Find out what a worker process receives under each start method before you change anything:
print sorted(_RATES) inside _convert(), and run the function with "fork" and with "spawn".
"""

import multiprocessing
from collections.abc import Iterable, Mapping

_RATES: dict[str, float] = {}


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
    _RATES.clear()
    _RATES.update(rates)
    context = multiprocessing.get_context(start_method)
    with context.Pool(workers, initializer=lambda: None) as pool:
        return pool.map(_convert, payments)
