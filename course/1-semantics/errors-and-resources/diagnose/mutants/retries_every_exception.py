# rejected by: test_other_errors_end_the_job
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
            last: Exception | None = None
            for _ in range(3):
                try:
                    copy(name)
                except Exception as error:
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
