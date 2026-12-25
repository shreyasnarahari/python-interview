# rejected by: test_failures_are_counted_and_logged
import logging
from collections.abc import Callable, Iterable
from typing import Any


class SaveError(Exception):
    pass


def import_customers(
    rows: Iterable[dict[str, Any]],
    save: Callable[[dict[str, Any]], None],
    logger: logging.Logger,
) -> tuple[int, int]:
    saved = failed = 0
    for number, row in enumerate(rows, start=1):
        customer = row.get("id")
        try:
            if customer is None:
                raise SaveError("the row has no id")
            save(row)
        except SaveError:
            failed += 1
            logger.error("row %d, customer %s: not saved", number, customer)
        else:
            saved += 1
    logger.info("import finished: %d saved, %d failed", saved, failed)
    return saved, failed
