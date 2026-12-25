import threading
from types import ModuleType, TracebackType

import pytest

from tests.concurrency import in_thread, look_at_every_line


class HookedLock:
    """A lock that calls a hook after each time it was acquired."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def hook(self) -> None:
        pass

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        taken = self._lock.acquire(blocking, timeout)
        if taken:
            self.hook()
        return taken

    def release(self) -> None:
        self._lock.release()

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.release()


class MeetingLock(HookedLock):
    """After being acquired, wait a moment for the other thread to hold its first lock too."""

    def __init__(self, meeting: threading.Barrier) -> None:
        super().__init__()
        self.meeting = meeting

    def hook(self) -> None:
        try:
            self.meeting.wait(timeout=0.2)
        except threading.BrokenBarrierError:
            pass  # the other thread is waiting for a lock, which is what we want


@pytest.mark.keeps
def test_moves_the_amount(subject: ModuleType) -> None:
    left, right = subject.Account(1, 10), subject.Account(2, 0)
    subject.transfer(left, right, 10)
    assert (left.balance, right.balance) == (0, 10)


@pytest.mark.keeps
@pytest.mark.parametrize("numbers", [(1, 2), (2, 1)])
def test_too_little_money_changes_nothing(subject: ModuleType, numbers: tuple[int, int]) -> None:
    left, right = subject.Account(numbers[0], 5), subject.Account(numbers[1], 5)
    with pytest.raises(subject.InsufficientFundsError):
        subject.transfer(left, right, 6)
    assert (left.balance, right.balance) == (5, 5)
    subject.transfer(left, right, 5)  # the locks are free again
    assert (left.balance, right.balance) == (0, 10)


def test_opposite_transfers_finish(subject: ModuleType) -> None:
    meeting = threading.Barrier(2)
    left, right = subject.Account(1, 10), subject.Account(2, 10)
    left.lock, right.lock = MeetingLock(meeting), MeetingLock(meeting)
    there = in_thread(subject.transfer, left, right, 1)
    back = in_thread(subject.transfer, right, left, 3)
    there.result(timeout=2)
    back.result(timeout=2)
    assert (left.balance, right.balance) == (12, 8)


def test_transfer_to_the_same_account_finishes(subject: ModuleType) -> None:
    account = subject.Account(1, 10)
    for amount in (4, 10):
        in_thread(subject.transfer, account, account, amount).result(timeout=1)
        assert account.balance == 10
    assert not account.lock.locked()


@pytest.mark.keeps
def test_no_thread_sees_money_on_its_way(subject: ModuleType) -> None:
    left, right = subject.Account(1, 10), subject.Account(2, 0)

    def total() -> int:
        with left.lock, right.lock:
            return int(left.balance + right.balance)

    totals = look_at_every_line(subject, lambda: subject.transfer(left, right, 4), total)
    assert set(totals) == {10}


@pytest.mark.keeps
def test_other_accounts_do_not_wait(subject: ModuleType) -> None:
    accounts = [subject.Account(number, 10) for number in range(4)]
    inside, leave = threading.Event(), threading.Event()

    class SlowLock(HookedLock):
        def hook(self) -> None:
            inside.set()
            leave.wait(5)

    accounts[0].lock = SlowLock()
    slow = in_thread(subject.transfer, accounts[0], accounts[1], 1)
    assert inside.wait(2), "transfer() did not take the lock of its account"
    try:
        in_thread(subject.transfer, accounts[2], accounts[3], 1).result(timeout=1)
    finally:
        leave.set()
    slow.result(timeout=2)
    assert [account.balance for account in accounts] == [9, 11, 9, 11]
