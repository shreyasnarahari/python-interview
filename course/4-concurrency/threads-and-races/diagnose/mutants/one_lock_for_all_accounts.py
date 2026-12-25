# rejected by: test_other_accounts_do_not_wait
import threading


class InsufficientFundsError(Exception):
    pass


class Account:
    def __init__(self, number: int, balance: int) -> None:
        self.number = number  # unique
        self.balance = balance
        self.lock = threading.Lock()


_EVERYTHING = threading.Lock()


def transfer(source: Account, target: Account, amount: int) -> None:
    with _EVERYTHING:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        source.balance -= amount
        target.balance += amount
