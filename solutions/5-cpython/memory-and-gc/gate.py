"""Reference for memory-and-gc/gate.

Cause: handle() registers a bound method, and a bound method holds its document. It is removed only
at the end of the function. Drafts leave earlier, and so does every request for which template() or
publish() raises an error. "finally" covers all ways out.

tracemalloc points to Document.__init__, where the rows are created. Nothing is wrong there. It
shows where memory comes from; who holds it is a question for gc.get_referrers().

An alternative is a WeakSet of documents. Then nobody can forget to remove one. But a document is
part of a cycle with its sections, so it would stay until the collector runs, and set_language()
would still translate documents that nobody needs.
"""

import gc
import tracemalloc
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path


@dataclass(frozen=True)
class Report:
    allocated_at: str = ""
    kept_by: str = ""
    environment: str = ""
    before: list[int] = field(default_factory=list)
    after: list[int] = field(default_factory=list)
    rejected: dict[str, str] = field(default_factory=dict)


REPORT = Report(
    allocated_at="service.py:25",
    kept_by="Service._listeners",
    environment="CPython 3.15.3, uv build with Clang, Linux x86-64 (WSL2), 25 December 2026",
    before=[268506, 355900, 443166, 530492, 617790, 705152],
    after=[7034, 7098, 7130, 7190, 7222, 7286],
    rejected={
        "template": "This cache has no limit, but only one entry for each kind of document.",
        "Service.recent": "The deque has a maximum length and drops the oldest name.",
        "Document.sections": "They form cycles, which the garbage collector finds and frees.",
    },
)


def _memory_by_line() -> dict[tuple[str, int], int]:
    gc.collect()
    snapshot = tracemalloc.take_snapshot().filter_traces(
        [
            tracemalloc.Filter(False, tracemalloc.__file__),
            tracemalloc.Filter(False, __file__),
        ]
    )
    return {
        (item.traceback[0].filename, item.traceback[0].lineno): item.size
        for item in snapshot.statistics("lineno")
    }


def growing_lines(run: Callable[[], object], rounds: int = 5) -> dict[str, int]:
    was_tracing = tracemalloc.is_tracing()
    if not was_tracing:
        tracemalloc.start()
    try:
        for _ in range(2):
            run()
        history = [_memory_by_line()]
        for _ in range(rounds):
            run()
            history.append(_memory_by_line())
    finally:
        if not was_tracing:
            tracemalloc.stop()
    growth: dict[str, int] = {}
    for line in history[-1]:
        sizes = [memory.get(line, 0) for memory in history]
        if all(later > earlier for earlier, later in zip(sizes, sizes[1:], strict=False)):
            growth[f"{Path(line[0]).name}:{line[1]}"] = (sizes[-1] - sizes[0]) // rounds
    return dict(sorted(growth.items(), key=lambda item: item[1], reverse=True))


@cache
def template(kind: str) -> str:
    if not kind.isalpha():
        raise ValueError(f"no template for {kind!r}")
    return f"[{kind}]" + "-" * 5_000


class Section:
    def __init__(self, document: "Document", number: int) -> None:
        self.document = document
        self.title = f"{document.name}, section {number}"


class Document:
    def __init__(self, name: str, language: str) -> None:
        self.name = name
        self.language = language
        self.rows = [f"{name}, row {number}" for number in range(50)]
        self.sections = [Section(self, number) for number in range(3)]

    def translate(self, language: str) -> None:
        self.language = language


class Service:
    def __init__(self, publish: Callable[[Document], str]) -> None:
        self.publish = publish
        self.language = "en"
        self.recent: deque[str] = deque(maxlen=20)
        self.requests: dict[str, int] = {}
        self._listeners: list[Callable[[str], None]] = []

    def set_language(self, language: str) -> None:
        self.language = language
        for listener in list(self._listeners):
            listener(language)

    def handle(self, user: str, kind: str) -> str:
        document = Document(f"{user}/{kind}", self.language)
        self._listeners.append(document.translate)
        try:
            self.recent.append(document.name)
            self.requests[kind] = self.requests.get(kind, 0) + 1
            if kind == "draft":
                return f"{document.name} is saved, not published"
            return template(kind) + self.publish(document)
        finally:
            self._listeners.remove(document.translate)
