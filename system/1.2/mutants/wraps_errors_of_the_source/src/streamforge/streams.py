"""Send events through plugins, one at a time."""

from collections.abc import AsyncGenerator, AsyncIterable, Generator, Iterable, Sequence

from streamforge.events import Event
from streamforge.plugins import Plugin


class TransformError(Exception):
    """A plugin has failed. The text does not contain the event, because it may be secret."""

    def __init__(self, plugin: str, position: int) -> None:
        super().__init__(f"plugin {plugin!r} failed for event {position}")
        self.plugin = plugin
        self.position = position


def _apply(plugins: Sequence[Plugin], event: Event, position: int) -> Event:
    for plugin in plugins:
        try:
            changed: object = plugin.transform(event)
            if not isinstance(changed, Event):
                raise TypeError("transform() must return an Event")
        except Exception as error:
            raise TransformError(plugin.name, position) from error
        event = changed
    return event


def transform(events: Iterable[Event], plugins: Iterable[Plugin]) -> Generator[Event]:
    return _transform(events, tuple(plugins))


def _transform(events: Iterable[Event], plugins: tuple[Plugin, ...]) -> Generator[Event]:
    source = iter(events)
    try:
        for position, event in enumerate(source):
            yield _apply(plugins, event, position)
    except TransformError:
        raise
    except Exception as error:
        raise TransformError("source", 0) from error
    finally:
        close = getattr(source, "close", None)
        if close is not None:
            close()


def transform_async(
    events: AsyncIterable[Event], plugins: Iterable[Plugin]
) -> AsyncGenerator[Event]:
    return _transform_async(events, tuple(plugins))


async def _transform_async(
    events: AsyncIterable[Event], plugins: tuple[Plugin, ...]
) -> AsyncGenerator[Event]:
    source, position = aiter(events), 0
    try:
        async for event in source:
            yield _apply(plugins, event, position)
            position += 1
    finally:
        aclose = getattr(source, "aclose", None)
        if aclose is not None:
            await aclose()
