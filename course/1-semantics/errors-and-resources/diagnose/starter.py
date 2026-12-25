"""Three symptoms in a backup job.

1. "The job says that everything is fine. Half of the files are missing."
2. "When it does fail, the message is always 'backup failed'. Nobody knows which file, or why."
3. "It cannot be stopped with Ctrl-C. And a typo in copy() was tried three times and then
   forgotten."

backup(names, copy, unlock) should:

- call copy(name) for every name, in order. If that raises OSError, try the same name again, up
  to 3 times in total;
- go on with the next name if one has failed 3 times. At the end, raise an ExceptionGroup with one
  BackupError for each of these names, in order. The error has the name in its attribute "name",
  and the last OSError as its __cause__;
- let every other error of copy() end the job at once and reach the caller unchanged;
- call unlock() exactly once at the end, whatever has happened;
- return the list of the names if all of them were copied.

Look for the places where an error disappears. There are three.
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
    try:
        for name in names:
            for _ in range(3):
                try:
                    copy(name)
                    done.append(name)
                    break
                except:  # try again
                    continue
        if not done:
            raise RuntimeError("backup failed")
    finally:
        unlock()
        return done
