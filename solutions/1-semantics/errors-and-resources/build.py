"""Reference for errors-and-resources/build.

atomic_writer(): the temporary file is in the same folder, because a rename is atomic only inside
of one file system. Its name contains random digits, so two writers do not meet. Every error
removes it, also KeyboardInterrupt, hence BaseException.

For a file that must survive a power failure, the folder has to be synced after the rename as
well. This version promises only that a reader never finds half of the content.

translate(): type(error).__mro__ lists the classes of the error from the closest to the most
general one, so the first hit is the right one. str() of a KeyError has quotes around the text,
because it shows the repr() of the key.
"""

import os
import secrets
import shutil
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import IO


@contextmanager
def atomic_writer(path: Path) -> Iterator[IO[str]]:
    """Replace path only after the new content is complete and on disk."""
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            shutil.copymode(path, temporary)
        temporary.replace(path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


@contextmanager
def translate(errors: Mapping[type[Exception], type[Exception]]) -> Iterator[None]:
    try:
        yield
    except Exception as error:
        for cls in type(error).__mro__:
            if cls in errors:
                new_type = errors[cls]
                if isinstance(error, new_type):
                    raise
                raise new_type(str(error)) from error
        raise
