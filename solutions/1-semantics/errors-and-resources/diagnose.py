"""Reference for errors-and-resources/diagnose.

1. "return" in finally throws away whatever error is on its way. That is how the job always
   ended well.
2. The bare "except" remembered nothing: not the name, and not the error.
3. The same "except" caught everything, also KeyboardInterrupt and NameError. Only OSError has a
   chance to go away by itself.

The "else" of the inner loop runs if the loop was not left with break, which means that all
attempts failed. The variable of "except ... as" disappears at the end of the clause, so the last
error needs a name of its own.
"""

from collections.abc import Callable, Iterable


class BackupError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"could not copy {name}")
        self.name = name


def backup(
    names: Iterable[str], copy: Callable[[str], None], unlock: Callable[[], None]
) -> list[str]:
    done: list[str] = []
    failures: list[BackupError] = []
    try:
        for name in names:
            last: OSError | None = None
            for _ in range(3):
                try:
                    copy(name)
                except OSError as error:
                    last = error
                else:
                    done.append(name)
                    break
            else:
                failure = BackupError(name)
                failure.__cause__ = last
                failures.append(failure)
    finally:
        unlock()
    if failures:
        raise ExceptionGroup("backup failed", failures)
    return done
