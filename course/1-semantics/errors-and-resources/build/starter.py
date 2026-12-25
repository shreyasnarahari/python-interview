"""Two context managers: one that never leaves half a file, one that explains errors."""

from collections.abc import Mapping
from contextlib import AbstractContextManager
from pathlib import Path
from typing import IO


def atomic_writer(path: Path) -> AbstractContextManager[IO[str]]:
    """Replace the content of a text file completely, or not at all.

    with atomic_writer(path) as stream:
        stream.write("new content")

    - Until the block ends, readers of path still see the old content.
    - The new content is synced to disk (os.fsync) before it replaces path.
    - An existing file keeps its permission bits; a new file gets the usual ones.
    - If the block raises anything, path is unchanged, no temporary file is left behind, and the
      error reaches the caller.
    - Two writers for the same path at the same time do not disturb each other. The last one that
      ends wins.
    """
    raise NotImplementedError


def translate(
    errors: Mapping[type[Exception], type[Exception]],
) -> AbstractContextManager[None]:
    """Replace errors of a library by errors that the caller of this module can understand.

    with translate({KeyError: ConfigError, OSError: StorageError}):
        ...

    - If the block raises an error of one of these types, or of a subclass, raise the new type
      with the text of the old error. The old error is the __cause__ of the new one.
    - If several types fit, the one that is closest to the class of the error counts, whatever the
      order in the mapping is.
    - An error that is already of the new type stays as it is, also if one of the types fits.
    - All other errors pass unchanged.
    """
    raise NotImplementedError
