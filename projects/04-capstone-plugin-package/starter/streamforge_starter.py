from collections.abc import AsyncGenerator, AsyncIterable, Generator, Iterable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Record:
    key: str
    text: str


@dataclass(frozen=True, slots=True)
class Result:
    key: str
    text: str


class Plugin(Protocol):
    name: str

    def transform(self, record: Record, /) -> Record: ...


class DiscoveryError(Exception):
    def __init__(self, spec: str, stage: str) -> None:
        super().__init__(f"plugin spec {spec!r} failed at stage {stage!r}")
        self.spec = spec
        self.stage = stage


class TransformError(Exception):
    stage = "transform"

    def __init__(self, plugin_name: str, record_index: int) -> None:
        super().__init__(f"plugin {plugin_name!r} failed for record index {record_index}")
        self.plugin_name = plugin_name
        self.record_index = record_index


def discover_plugins(specs: Iterable[str]) -> tuple[Plugin, ...]:
    """EXERCISE: import module:attribute specs in order and validate each plugin."""
    raise NotImplementedError


class Pipeline:
    def __init__(self, plugins: Iterable[Plugin]) -> None:
        self._plugins = tuple(plugins)

    def stream(self, records: Iterable[Record]) -> Generator[Result, None, None]:
        """EXERCISE: transform lazily in stage order and close a closable source."""
        if False:
            yield Result("", "")
        raise NotImplementedError

    def collect(self, records: Iterable[Record]) -> list[Result]:
        stream = self.stream(records)
        try:
            return list(stream)
        finally:
            stream.close()


class AsyncPipeline:
    def __init__(self, plugins: Iterable[Plugin]) -> None:
        self._plugins = tuple(plugins)

    def stream(self, records: AsyncIterable[Record]) -> AsyncGenerator[Result, None]:
        return self._stream(records)

    async def _stream(self, records: AsyncIterable[Record]) -> AsyncGenerator[Result, None]:
        """EXERCISE: match sync semantics and clean up on failure or cancellation."""
        if False:
            yield Result("", "")
        raise NotImplementedError

    async def collect(self, records: AsyncIterable[Record]) -> list[Result]:
        stream = self.stream(records)
        try:
            return [result async for result in stream]
        finally:
            await stream.aclose()
