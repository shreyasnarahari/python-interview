"""Reference for a-quiet-importer.

"except Exception" caught a KeyError from a renamed column in the same way as a refused customer,
and logged both at a level that nobody sees. The number of errors was never increased.

Rows went into the log as a whole. Choosing the fields that may be shown is safer than removing the
ones that may not: the next secret field will be called something else.
"""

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
            logger.exception("row %d, customer %s: not saved", number, customer)
        else:
            saved += 1
    logger.info("import finished: %d saved, %d failed", saved, failed)
    return saved, failed
