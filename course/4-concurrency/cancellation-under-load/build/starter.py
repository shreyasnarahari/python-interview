"""Process a stream with several workers, and return the results in order."""

from collections.abc import AsyncGenerator, AsyncIterable, Awaitable, Callable


class UnexpectedCancellationError(Exception):
    """The source or the handler raised CancelledError, although nobody cancelled them."""


def ordered_map[T, R](
    source: AsyncIterable[T],
    handle: Callable[[T], Awaitable[R]],
    *,
    workers: int,
    window: int,
) -> AsyncGenerator[R]:
    """Yield handle(item) for every item of the source, in the order of the source.

    async with aclosing(ordered_map(pages(), download, workers=4, window=16)) as results:
        async for result in results:
            ...

    Speed and memory:
    - Up to workers calls of handle() run at the same time.
    - At most window items have been read from the source without their result having been
      yielded. One slow item therefore holds up the results behind it, but it cannot fill the
      memory with them.
    - A result is yielded as soon as it is ready and all earlier ones have been yielded, even if
      the source needs a long time for its next item.

    Errors:
    - If handle(item) raises, the results of all earlier items come first. Then the error
      reaches the caller unchanged.
    - If the source raises, the results of all items it gave come first. Then the error reaches
      the caller unchanged.
    - If one of them raises CancelledError although nobody cancelled it, treat that as a failure
      in the same place and raise UnexpectedCancellationError.

    Cleanup, whenever the generator ends: after the last item, after an error, when the caller
    is cancelled, or when it closes the generator early:
    - no call of handle() is running any more, and its cleanup is done;
    - the source has been closed, if it has an aclose() method.

    Raise ValueError if workers is below 1 or window is below workers. This may happen at the
    call or at the first item.
    """
    raise NotImplementedError
