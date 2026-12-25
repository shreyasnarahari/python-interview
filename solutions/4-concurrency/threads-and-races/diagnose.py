"""Reference for threads-and-races/diagnose.

Cause: transfer(a, b) takes a then b, and transfer(b, a) takes b then a. If each thread gets
its first lock, both wait forever for the second one. The stacks show two threads on the inner
"with" line, each waiting for the lock that the other one holds.

Repair: every thread takes the locks in one global order, here by account number. Then the
thread that holds the highest lock never waits for a lower one, so no circle can form.

Rejected alternatives: RLock helps only a thread that waits for itself. One lock for all
accounts works, but makes every transfer wait. A timeout turns the deadlock into a failure that
each caller has to handle.
"""

import threading


class InsufficientFundsError(Exception):
    pass


class Account:
    def __init__(self, number: int, balance: int) -> None:
        self.number = number  # unique
        self.balance = balance
        self.lock = threading.Lock()


def transfer(source: Account, target: Account, amount: int) -> None:
    if source is target:
        with source.lock:
            if source.balance < amount:
                raise InsufficientFundsError(source.number)
        return
    first, second = sorted((source, target), key=lambda account: account.number)
    with first.lock, second.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        source.balance -= amount
        target.balance += amount
