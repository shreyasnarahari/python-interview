import hashlib
import json
from pathlib import Path
from types import ModuleType

LOG = Path(__file__).parents[1] / "incident.log"
# The answers, in a form that you cannot read by accident: hanging, cause, logger and missing
# field, joined by spaces. Two fields are right.
ANSWERS = {
    "aca58aa8b912664c71fc474ef95575342501fe61b712ab279bae8eb04822d5ea",
    "4d6dedb1bf329f60d1afe795aa383862682680bf061fef5913400c89a430d22b",
}


def line(event: str, trace: str = "t-1", operation: str = "load", **fields: object) -> str:
    names = {"event": event, "trace_id": trace, "operation": operation, "time": "12:00"}
    return json.dumps(names | fields)


def test_unfinished_operations(subject: ModuleType) -> None:
    log = [
        line("started", "t-1", "load", time="1"),
        line("started", "t-2", "load", time="2"),
        line("started", "t-1", "save", time="3"),
        line("finished", "t-1", "load", time="4"),
        line("finished", "t-3", "load", time="5"),
        line("failed", "t-2", "load", time="6"),
    ]
    found = [tuple(operation) for operation in subject.unfinished(iter(log))]
    assert found == [("t-2", "load", "2"), ("t-1", "save", "3")]
    assert subject.unfinished([]) == []


def test_repeated_operations(subject: ModuleType) -> None:
    log = [
        line("started", time="1"),
        line("finished", time="2"),
        line("started", time="3"),
        line("started", time="4"),
        line("finished", time="5"),
        line("started", time="6"),
    ]
    assert [operation.started for operation in subject.unfinished(log)] == ["3", "6"]


def test_common_fields(subject: ModuleType) -> None:
    log = [
        json.dumps({"logger": "a", "event": "x", "size": 1}),
        json.dumps({"logger": "b", "event": "x", "user": "ada"}),
        json.dumps({"logger": "a", "event": "y", "size": None, "extra": 1}),
    ]
    assert subject.common_fields(iter(log)) == {
        "a": {"logger", "event", "size"},
        "b": {"logger", "event", "user"},
    }


def test_damaged_lines(subject: ModuleType) -> None:
    log = [
        '"event": "started", "trace_id": "t-9"}',
        "",
        "[1, 2]",
        "5",
        '{"event": "started"}',
        '{"logger": "a", "event": "x"}',
        line("started", time="1"),
    ]
    assert [operation.trace_id for operation in subject.unfinished(log)] == ["t-1"]
    assert subject.common_fields(log) == {"a": {"logger", "event"}}


def test_the_answer(subject: ModuleType) -> None:
    text = LOG.read_text(encoding="utf-8")
    assert all(part and part in text for part in subject.ANSWER), "use names from the log"
    digest = hashlib.sha256(" ".join(subject.ANSWER).encode()).hexdigest()
    assert digest in ANSWERS, "at least one of the four parts is not right"


def test_the_reasoning(subject: ModuleType) -> None:
    assert len(subject.REASONING) >= 150
