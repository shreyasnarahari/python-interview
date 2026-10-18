from collections.abc import AsyncGenerator, AsyncIterable, Awaitable, Generator, Iterable
from typing import Protocol, runtime_checkable

from streamforge.errors import TransformError
from streamforge.models import Plugin, Record, Result


@runtime_checkable
class _Closable(Protocol):
    def close(self) -> object: ...


@runtime_checkable
class _AsyncClosable(Protocol):
    def aclose(self) -> Awaitable[object]: ...


class _Processor:
    def __init__(self, plugins: Iterable[Plugin]) -> None:
        self._plugins = tuple(plugins)

    def _process(self, record: Record, index: int) -> Result:
        current = record
        for plugin in self._plugins:
            try:
                transformed = plugin.transform(current)
                if not isinstance(transformed, Record):
                    raise TypeError("transform must return a Record")
            except Exception as error:
                raise TransformError(plugin.name, index) from error
            current = transformed
        return Result(current.key, current.text)


class Pipeline(_Processor):
    """Apply an ordered plugin sequence to a synchronous record stream."""

    def stream(self, records: Iterable[Record]) -> Generator[Result, None, None]:
        iterator = iter(records)
        try:
            for index, record in enumerate(iterator):
                yield self._process(record, index)
        finally:
            if isinstance(iterator, _Closable):
                iterator.close()

    def collect(self, records: Iterable[Record]) -> list[Result]:
        stream = self.stream(records)
        try:
            return list(stream)
        finally:
            stream.close()


class AsyncPipeline(_Processor):
    """Apply the same sequential semantics to an asynchronous record stream."""

    def stream(self, records: AsyncIterable[Record]) -> AsyncGenerator[Result, None]:
        return self._stream(records)

    async def _stream(self, records: AsyncIterable[Record]) -> AsyncGenerator[Result, None]:
        iterator = records.__aiter__()
        index = 0
        try:
            async for record in iterator:
                yield self._process(record, index)
                index += 1
        finally:
            if isinstance(iterator, _AsyncClosable):
                await iterator.aclose()

    async def collect(self, records: AsyncIterable[Record]) -> list[Result]:
        stream = self.stream(records)
        try:
            return [result async for result in stream]
        finally:
            await stream.aclose()
