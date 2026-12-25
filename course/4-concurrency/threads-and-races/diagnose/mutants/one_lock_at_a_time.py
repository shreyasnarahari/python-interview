# rejected by: test_no_thread_sees_money_on_its_way
import threading


class InsufficientFundsError(Exception):
    pass


class Account:
    def __init__(self, number: int, balance: int) -> None:
        self.number = number  # unique
        self.balance = balance
        self.lock = threading.Lock()


def transfer(source: Account, target: Account, amount: int) -> None:
    with source.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        source.balance -= amount
    with target.lock:
        target.balance += amount
