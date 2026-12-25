# rejected by: test_failures_are_reported_with_name_and_cause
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
        if failures:
            raise ExceptionGroup("backup failed", failures)
    finally:
        unlock()
        return done
