# rejected by: test_unknown_currency_raises_key_error
import multiprocessing
from collections.abc import Iterable, Mapping

_RATES: dict[str, float] = {}


def _use_rates(rates: Mapping[str, float]) -> None:
    """Runs once in each worker."""
    _RATES.clear()
    _RATES.update(rates)


def _convert(payment: tuple[str, float]) -> float:
    currency, amount = payment
    return round(amount * _RATES.get(currency, 0), 2)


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
