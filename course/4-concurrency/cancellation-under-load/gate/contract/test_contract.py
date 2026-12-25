import asyncio
import random
from collections import Counter
from collections.abc import AsyncIterator, Iterable
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import within


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Service:
    """A scripted remote service. "plan" maps a job ID to what its attempts do, one by one."""

    def __init__(
        self, subject: ModuleType, plan: dict[int, list[str]] | None = None, *, limit: int = 1000
    ) -> None:
        self.subject, self.plan, self.limit = subject, plan or {}, limit
        self.attempts: Counter[int] = Counter()
        self.done: Counter[int] = Counter()  # how often the work of a job was really done
        self.job_of_key: dict[str, int] = {}
        self.state: dict[int, str] = {}
        self.running = self.most = self.read = self.finished = self.most_waiting = 0
        self.closed = False

    async def jobs(self, ids: Iterable[int]) -> AsyncIterator[Any]:
        try:
            for job_id in ids:
                self.read += 1
                self.state[job_id] = "read"
                self.most_waiting = max(self.most_waiting, self.read - self.finished)
                assert self.most_waiting <= self.limit, "read too far ahead of the workers"
                yield self.subject.Job(job_id, "payload")
        finally:
            self.closed = True

    def do_the_work(self, job_id: int, key: str) -> None:
        if key not in self.job_of_key:
            self.job_of_key[key] = job_id
            self.done[job_id] += 1

    async def send(self, job: Any, *, key: str) -> None:
        job_id = job.job_id
        steps = self.plan.get(job_id, [])
        attempt = self.attempts[job_id]
        self.attempts[job_id] += 1
        self.running += 1
        self.most = max(self.most, self.running)
        self.state[job_id] = "sending"
        try:
            await self.act(steps[attempt] if attempt < len(steps) else "ok", job_id, key)
            self.do_the_work(job_id, key)
            self.finished += 1
            self.state[job_id] = "finished"
        except self.subject.TransientTransportError:
            self.state[job_id] = "waiting for a retry"
            raise
        except InjectedError:
            self.state[job_id] = "failed"
            raise
        except asyncio.CancelledError:
            self.state[job_id] = "cancelled"
            raise
        finally:
            self.running -= 1

    async def act(self, step: str, job_id: int, key: str) -> None:
        match step:
            case "transient":
                raise self.subject.TransientTransportError
            case "broken":
                raise InjectedError
            case "cancelled":
                raise asyncio.CancelledError
            case "silent":
                self.do_the_work(job_id, key)  # done, but the answer never arrives
                await asyncio.sleep(60)
            case "forever":
                await asyncio.sleep(60)
            case "slow":
                await turns(3)

    def assert_clean(self) -> None:
        assert self.running == 0, "a send was still running"
        assert self.closed or self.read == 0, "the source was left open"


def no_delay(_: int) -> float:
    return 0


async def test_delivers_100_000_jobs_within_the_bounds(subject: ModuleType) -> None:
    size = 100_000
    # Every tenth job takes a few turns of the loop, so that the workers get out of step.
    slow = {job_id: ["slow"] for job_id in range(0, size, 10)}
    service = Service(subject, slow, limit=128 + 32 + 1)
    summary = await within(
        8, subject.ingest(service.jobs(range(size)), service, attempt_timeout=30, delay=no_delay)
    )
    assert (summary.delivered, summary.retries) == (size, 0)
    assert len(service.done) == size
    assert service.most <= 32
    service.assert_clean()


async def test_uses_all_workers_and_reads_ahead(subject: ModuleType) -> None:
    service = Service(subject, dict.fromkeys(range(100), ["forever"]))
    source = service.jobs(range(100))
    task = asyncio.create_task(
        subject.ingest(source, service, in_flight=4, capacity=8, attempt_timeout=30, delay=no_delay)
    )
    await turns(100)
    assert service.running == 4
    assert 12 <= service.read <= 13
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await within(1, task)
    service.assert_clean()


async def test_retries_only_what_may_succeed(subject: ModuleType) -> None:
    service = Service(subject, {1: ["transient"], 2: ["forever", "transient"]})
    waits: list[int] = []

    def delay(attempt: int) -> float:
        waits.append(attempt)
        return 0

    summary = await within(
        2,
        subject.ingest(
            service.jobs(range(5)), service, in_flight=2, attempt_timeout=0.02, delay=delay
        ),
    )
    assert (summary.delivered, summary.retries) == (5, 3)
    assert sorted(waits) == [1, 1, 2]
    assert service.attempts == {0: 1, 1: 2, 2: 3, 3: 1, 4: 1}


async def test_repeated_work_is_done_once(subject: ModuleType) -> None:
    service = Service(subject, {1: ["silent"], 3: ["silent", "silent"]})
    await within(
        2,
        subject.ingest(
            service.jobs([1, 2, 3, 2, 4]),
            service,
            in_flight=2,
            attempt_timeout=0.02,
            delay=no_delay,
        ),
    )
    assert service.done == {1: 1, 2: 1, 3: 1, 4: 1}


@pytest.mark.parametrize("steps", [["transient"] * 9, ["forever"] * 9], ids=lambda s: s[0])
async def test_used_up_attempts_end_the_batch(subject: ModuleType, steps: list[str]) -> None:
    service = Service(subject, {3: steps})
    with pytest.raises(ExceptionGroup) as caught:
        await within(
            2,
            subject.ingest(
                service.jobs(range(500)), service, in_flight=2, attempt_timeout=0.02, delay=no_delay
            ),
        )
    [error] = caught.value.exceptions
    assert isinstance(error, subject.DeliveryError)
    expected = TimeoutError if steps[0] == "forever" else subject.TransientTransportError
    assert isinstance(error.__cause__, expected)
    assert service.attempts[3] == 3
    service.assert_clean()


async def test_permanent_failure_with_a_full_queue(subject: ModuleType) -> None:
    plan = {1: ["broken"]} | {number: ["forever"] for number in range(2, 500)}
    service = Service(subject, {0: ["slow", "ok"], **plan})
    with pytest.raises(ExceptionGroup) as caught:
        await within(
            1,
            subject.ingest(
                service.jobs(range(500)), service, in_flight=2, capacity=1, delay=no_delay
            ),
        )
    assert [type(error) for error in caught.value.exceptions] == [InjectedError]
    assert service.attempts[1] == 1
    service.assert_clean()


@pytest.mark.parametrize("in_flight", [1, 3])
async def test_unexpected_cancellation_is_a_failure(subject: ModuleType, in_flight: int) -> None:
    service = Service(subject, {2: ["cancelled"]})
    with pytest.raises(ExceptionGroup) as caught:
        await within(
            1,
            subject.ingest(
                service.jobs(range(500)), service, in_flight=in_flight, capacity=2, delay=no_delay
            ),
        )
    assert [type(error) for error in caught.value.exceptions] == [subject.DeliveryError]
    assert service.attempts[2] == 1
    service.assert_clean()


async def test_cancelling_during_a_long_delay(subject: ModuleType) -> None:
    service = Service(subject, {0: ["transient"] * 9})
    source = service.jobs(range(500))
    task = asyncio.create_task(
        subject.ingest(source, service, in_flight=1, capacity=1, delay=lambda _: 2)
    )
    await turns(20)
    assert service.attempts[0] == 1 and not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await within(1, task)
    assert service.attempts[0] == 1, "another attempt was made after the cancellation"
    service.assert_clean()


async def test_cancelling_at_any_turn_leaves_nothing_behind(subject: ModuleType) -> None:
    for turn in range(1, 50):
        plan = {number: ["transient", "slow"] for number in range(0, 200, 3)}
        service = Service(subject, plan)
        source = service.jobs(range(200))
        task = asyncio.create_task(
            subject.ingest(source, service, in_flight=3, capacity=2, delay=no_delay)
        )
        await turns(turn)
        assert not task.done()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await within(1, task)
        service.assert_clean()


async def test_every_job_is_accounted_for_under_random_load(subject: ModuleType) -> None:
    for seed in range(40):
        chance = random.Random(seed)
        size = chance.randint(0, 80)
        kinds = [["ok"], ["slow"], ["transient"], ["transient", "slow"], ["slow"]]
        plan = {number: chance.choice(kinds) for number in range(size)}
        if size and chance.random() < 0.5:
            plan[chance.randrange(size)] = ["broken"]
        service = Service(subject, plan)
        in_flight, capacity = chance.randint(1, 6), chance.randint(1, 6)
        try:
            summary = await within(
                1,
                subject.ingest(
                    service.jobs(range(size)),
                    service,
                    in_flight=in_flight,
                    capacity=capacity,
                    delay=no_delay,
                ),
            )
            assert summary.delivered == service.finished == size, seed
            succeeded = True
        except ExceptionGroup:
            succeeded = False
        service.assert_clean()
        assert service.most <= in_flight, seed
        assert service.most_waiting <= capacity + in_flight + 1, seed

        # Every job that was read has exactly one fate, and "sending" is not one of them.
        fates = Counter(service.state.values())
        assert fates.total() == service.read, seed
        assert fates["sending"] == 0, seed
        assert fates["finished"] == service.finished == service.done.total(), seed
        assert fates["failed"] == (0 if succeeded else 1), seed
        assert not succeeded or set(fates) <= {"finished"}, seed
