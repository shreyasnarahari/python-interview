# rejected by: test_opposite_transfers_finish
import threading


class InsufficientFundsError(Exception):
    pass


class Account:
    def __init__(self, number: int, balance: int) -> None:
        self.number = number  # unique
        self.balance = balance
        self.lock = threading.RLock()


def transfer(source: Account, target: Account, amount: int) -> None:
    with source.lock, target.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        source.balance -= amount
        target.balance += amount
