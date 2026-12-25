"""Time: 20 minutes.

Symptom: the nightly import says "done, 0 errors", but half of the customers are missing. The log
does not help. Somebody has also found passwords in it.

import_customers(rows, save, logger) passes each row to save(). It should:

- go on after a row that fails with SaveError, and return how many were saved and how many failed;
- log each failure as an error, with the number of the row, beginning with 1, the id of the
  customer, and the traceback. Password and e-mail address never appear in the log, nor in the
  traceback, whose text is up to save();
- not hide anything else: an error that is not a SaveError is a bug, and comes through;
- log one line at the end, with level INFO, that has both numbers.

rows are dictionaries with id, email and password. A row without an id has failed as well, without a
call of save(), and its id is shown as None.
"""

import logging
from collections.abc import Callable, Iterable
from typing import Any


class SaveError(Exception):
    """The database has refused a customer."""


def import_customers(
    rows: Iterable[dict[str, Any]],
    save: Callable[[dict[str, Any]], None],
    logger: logging.Logger,
) -> tuple[int, int]:
    saved = 0
    errors = 0
    for row in rows:
        logger.debug("saving %s", row)
        try:
            save(row)
        except Exception as error:
            logger.debug(f"problem with {row}: {error}")
        else:
            saved += 1
    logger.info("done, %d errors", errors)
    return saved, errors
