import asyncio
from types import ModuleType

import pytest


class PrimaryError(Exception):
    pass


class BackupError(Exception):
    pass


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Attempt:
    """One scripted attempt. It ends when a test calls finish(), and cleans up slowly."""

    def __init__(self, result: str | Exception, *, cleanup_error: Exception | None = None) -> None:
        self.result, self.cleanup_error = result, cleanup_error
        self.started, self.ended = asyncio.Event(), False
        self.may_finish = asyncio.Event()

    def finish(self) -> "Attempt":
        self.may_finish.set()
        return self

    async def __call__(self) -> str:
        self.started.set()
        try:
            await self.may_finish.wait()
            if isinstance(self.result, Exception):
                raise self.result
            return self.result
        except asyncio.CancelledError:
            await turns(5)
            if self.cleanup_error is not None:
                raise self.cleanup_error from None
            raise
        finally:
            self.ended = True


async def test_no_backup_when_the_primary_is_quick(subject: ModuleType) -> None:
    primary, backup = Attempt("primary").finish(), Attempt("backup").finish()
    async with asyncio.timeout(1):
        assert await subject.hedged(primary, backup, delay=60) == "primary"
    assert not backup.started.is_set()


async def test_backup_wins_and_the_primary_has_ended(subject: ModuleType) -> None:
    primary, backup = Attempt("primary"), Attempt("backup").finish()
    async with asyncio.timeout(1):
        assert await subject.hedged(primary, backup, delay=0.01) == "backup"
    assert primary.ended, "the loser was still cleaning up when hedged() returned"


async def test_primary_can_still_win_after_the_delay(subject: ModuleType) -> None:
    primary, backup = Attempt("primary"), Attempt("backup")
    task = asyncio.create_task(subject.hedged(primary, backup, delay=0.01))
    async with asyncio.timeout(1):
        await backup.started.wait()
        primary.finish()
        assert await task == "primary"
    assert backup.ended, "the loser was still cleaning up when hedged() returned"


async def test_early_failure_starts_the_backup_at_once(subject: ModuleType) -> None:
    primary, backup = Attempt(PrimaryError()).finish(), Attempt("backup").finish()
    async with asyncio.timeout(1):
        assert await subject.hedged(primary, backup, delay=60) == "backup"


@pytest.mark.parametrize("failing", ["primary", "backup"])
async def test_one_late_failure_is_not_the_end(subject: ModuleType, failing: str) -> None:
    primary = Attempt(PrimaryError() if failing == "primary" else "primary")
    backup = Attempt(BackupError() if failing == "backup" else "backup")
    task = asyncio.create_task(subject.hedged(primary, backup, delay=0.01))
    first, second = (primary, backup) if failing == "primary" else (backup, primary)
    async with asyncio.timeout(1):
        await backup.started.wait()
        first.finish()
        await turns(10)
        assert not task.done()
        second.finish()
        assert await task == ("backup" if failing == "primary" else "primary")


async def test_both_failures_are_reported(subject: ModuleType) -> None:
    primary, backup = Attempt(PrimaryError()), Attempt(BackupError())
    task = asyncio.create_task(subject.hedged(primary, backup, delay=0.01))
    async with asyncio.timeout(1):
        await backup.started.wait()
        backup.finish()
        await turns(10)
        primary.finish()
        with pytest.raises(ExceptionGroup) as caught:
            await task
    assert [type(error) for error in caught.value.exceptions] == [PrimaryError, BackupError]


async def test_failing_cleanup_does_not_hide_the_winner(subject: ModuleType) -> None:
    primary = Attempt("primary", cleanup_error=PrimaryError())
    async with asyncio.timeout(1):
        assert await subject.hedged(primary, Attempt("backup").finish(), delay=0.01) == "backup"
    assert primary.ended


@pytest.mark.parametrize("moment", ["during the delay", "while both run"])
async def test_cancellation_ends_every_attempt(subject: ModuleType, moment: str) -> None:
    primary, backup = Attempt("primary"), Attempt("backup")
    delay = 60 if moment == "during the delay" else 0.01
    task = asyncio.create_task(subject.hedged(primary, backup, delay=delay))
    async with asyncio.timeout(1):
        await (primary if delay == 60 else backup).started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert primary.ended
    assert backup.ended == backup.started.is_set()
