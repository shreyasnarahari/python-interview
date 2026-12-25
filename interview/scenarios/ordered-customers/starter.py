"""CI3 with new constraints: in order for each customer, side by side for all of them.

See ../../company-inspired/exercises.md.
"""

from collections.abc import AsyncIterable, Awaitable, Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Job:
    customer: str
    number: int


@dataclass
class Report:
    """The numbers of all jobs that were read, each in exactly one of the lists."""

    handled: list[int] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)


async def ingest(
    jobs: AsyncIterable[Job],
    handle: Callable[[Job], Awaitable[None]],
    *,
    limit: int = 32,
    window: int = 128,
) -> Report:
    """Handle all jobs. Those of one customer run one after the other, in the order of the source.

    - Jobs of different customers run at the same time, but never more than limit. A customer whose
      job takes long does not hold back others.
    - At most window jobs have been read and are not finished yet. The source may be endless, so
      read only as far as that.
    - If handle() raises an Exception, this job has failed. A later job of the same customer could
      build on it, so all of them are skipped: they count as read, and handle() is not called.
      Other customers go on.
    - An error of the source ends everything: running calls of handle() are cancelled and awaited,
      and the error comes through as it is.
    - If ingest() is cancelled, CancelledError comes through, and nothing of it is running any more.
    - limit and window below 1 raise ValueError.

    handle() repeats attempts itself, and jobs may be delivered twice. Both are not your problem
    here.
    """
    raise NotImplementedError
