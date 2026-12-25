"""Reference for observability/gate.

How sure? The log shows that the recount started a second before the first failure, never ended,
and works on the table that the waiting connections want. It does not show that connection 3
belongs to the recount. That is the missing link, and the field trace_id would have been the proof.
Another way to be certain is to repeat it: start the recount in a test system and place an order.
"""

import json
from collections.abc import Iterable, Iterator
from typing import NamedTuple


class Operation(NamedTuple):
    trace_id: str
    name: str
    started: str


class Answer(NamedTuple):
    hanging: str
    cause: str
    logger: str
    missing_field: str


ANSWER = Answer(
    hanging="stock.reserve", cause="stock.recount", logger="db.pool", missing_field="trace_id"
)
REASONING = (
    "All failed requests have started stock.reserve and not finished it, so the TimeoutError is "
    "only the consequence. Outside of requests, one more operation is unfinished: stock.recount, "
    "which began just before the first failure. The pool warns about one connection that holds "
    "locks on the table stock from that moment on. The failed mails and the slow card service "
    "belong to requests that were answered with 200."
)


def _records(lines: Iterable[str]) -> Iterator[dict[str, object]]:
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            yield record


def unfinished(lines: Iterable[str]) -> list[Operation]:
    running: list[Operation] = []
    for record in _records(lines):
        match record:
            case {
                "event": "started",
                "trace_id": str(trace),
                "operation": str(name),
                "time": str(time),
            }:
                running.append(Operation(trace, name, time))
            case {"event": "finished", "trace_id": str(trace), "operation": str(name)}:
                for index in reversed(range(len(running))):
                    if running[index][:2] == (trace, name):
                        del running[index]
                        break
    return running


def common_fields(lines: Iterable[str]) -> dict[str, set[str]]:
    common: dict[str, set[str]] = {}
    for record in _records(lines):
        match record:
            case {"logger": str(logger)}:
                common[logger] = common.get(logger, set(record)) & set(record)
    return common


if __name__ == "__main__":
    from pathlib import Path

    folder = "course/3-engineering/observability/gate"
    log = Path(folder, "incident.log").read_text(encoding="utf-8").splitlines()
    print(*unfinished(log), sep="\n")
    print(common_fields(log))
