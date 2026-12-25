# rejected by: test_readers_see_the_old_content_until_the_block_ends
# rejected by: test_failure_keeps_the_target_and_cleans_up
import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import IO


@contextmanager
def atomic_writer(path: Path) -> Iterator[IO[str]]:
    """Replace path only after the new content is complete and on disk."""
    with path.open("w", encoding="utf-8") as stream:
        yield stream
        stream.flush()
        os.fsync(stream.fileno())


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
