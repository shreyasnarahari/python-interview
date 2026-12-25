"""A service that makes documents. After a week it needs gigabytes. Do not change this file."""

from collections import deque
from collections.abc import Callable
from functools import cache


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
    """publish() turns a document into text. It may take long, and the language may change."""

    def __init__(self, publish: Callable[[Document], str]) -> None:
        self.publish = publish
        self.language = "en"
        self.recent: deque[str] = deque(maxlen=20)
        self.requests: dict[str, int] = {}
        self._listeners: list[Callable[[str], None]] = []

    def set_language(self, language: str) -> None:
        """Change the language of everything that is being worked on, and of what comes later."""
        self.language = language
        for listener in list(self._listeners):
            listener(language)

    def handle(self, user: str, kind: str) -> str:
        document = Document(f"{user}/{kind}", self.language)
        self._listeners.append(document.translate)
        self.recent.append(document.name)
        self.requests[kind] = self.requests.get(kind, 0) + 1
        if kind == "draft":
            return f"{document.name} is saved, not published"
        text = template(kind) + self.publish(document)
        self._listeners.remove(document.translate)
        return text
