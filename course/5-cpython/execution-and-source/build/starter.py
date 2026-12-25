"""Count calls and lines of a few functions, and leave the rest of the program alone."""

from collections.abc import Callable
from types import TracebackType


class Tracer:
    """Watch some functions with sys.monitoring while a "with" block runs.

        with Tracer(parse, load) as tracer:
            main()
        tracer.calls  # {"parse": 3, "load": 1}
        tracer.lines  # {("parse", 12): 3, ("parse", 13): 40, ...}

    - calls maps the qualified name of a function to how often it began to run. Going on after a
      yield is not a new beginning. lines maps the name and the line number in the file to how
      often the line began to run. Functions and lines that never ran are not listed.
    - A function that is defined inside a watched one is watched too, under its own qualified
      name, for example "outer.<locals>.inner". This holds at any depth.
    - Calls in all threads count, not only those in the thread that entered the block.
    - Everything else runs at full speed: Python is told to report events of the watched functions
      only. Do not ask for events of the whole program, and do not use sys.settrace or
      sys.setprofile.
    - With once=True, the only question is what has run. Every count is then 1, and Python stops
      reporting a place after the first time, so that a loop with a million rounds costs nothing.
    - Other tools, such as a debugger or a coverage tool, may be active. Take a tool ID that is
      free. If there is none, raise RuntimeError and change nothing.
    - After the block, also if it raised an error, the tool ID is free again and no event of any
      watched function is switched on. The error itself is not hidden.
    - The counts can be read after the block. The same Tracer can be entered again, and then goes
      on counting.
    """

    def __init__(self, *functions: Callable[..., object], once: bool = False) -> None:
        raise NotImplementedError

    def __enter__(self) -> "Tracer":
        raise NotImplementedError

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        raise NotImplementedError
