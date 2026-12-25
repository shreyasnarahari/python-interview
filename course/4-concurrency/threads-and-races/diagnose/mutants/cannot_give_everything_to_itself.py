# rejected by: test_transfer_to_the_same_account_finishes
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
            if source.balance <= amount:
                raise InsufficientFundsError(source.number)
        return
    first, second = sorted((source, target), key=lambda account: account.number)
    with first.lock, second.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        source.balance -= amount
        target.balance += amount
