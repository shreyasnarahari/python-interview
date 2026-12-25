# rejected by: test_opposite_transfers_finish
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
        return
    with source.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        if target.lock.acquire(timeout=0.05):
            try:
                source.balance -= amount
                target.balance += amount
            finally:
                target.lock.release()
