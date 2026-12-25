# rejected by: test_each_call_uses_its_own_rates
import multiprocessing
from collections.abc import Iterable, Mapping

_RATES: dict[str, float] = {}
_FIRST: dict[str, float] = {}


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
    if not _FIRST:
        _FIRST.update(rates)
    context = multiprocessing.get_context(start_method)
    with context.Pool(workers, initializer=_use_rates, initargs=(_FIRST,)) as pool:
        return pool.map(_convert, payments)
