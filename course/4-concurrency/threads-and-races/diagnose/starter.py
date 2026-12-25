"""Symptom: about once a day, transfers stop. The process is alive, uses no CPU and logs nothing.

transfer() moves money between two accounts. It should:

- move the amount, or raise InsufficientFundsError and change nothing;
- never let another thread see money that has left one account but not reached the other. A
  thread that wants a consistent picture takes the locks of all accounts it reads, in the order
  of their numbers;
- always finish, whatever other transfers run at the same time. That includes a transfer from
  an account to itself, which changes nothing;
- never make transfers between other accounts wait.

Reproduce the problem before you repair it. Write a small script with two threads in which each
thread takes its first lock and then meets the other one at a threading.Barrier. Call
faulthandler.dump_traceback_later(2, exit=True) first, and read which line each thread is
waiting on.

Keep one lock per account in account.lock, and take it with "with" or acquire(). The contract
replaces these locks with ones that force the problem.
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
    with source.lock:
        if source.balance < amount:
            raise InsufficientFundsError(source.number)
        with target.lock:
            source.balance -= amount
            target.balance += amount
