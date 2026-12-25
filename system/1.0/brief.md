# streamforge 1.0: a command and a library

A service writes its events as lines of JSON. Build a package that reads them, however many there are, and counts them by level. You begin with an empty folder, and decide about the modules yourself. Only what is described here is fixed.

## The library

`import streamforge` gives exactly these names, listed in `__all__`:

- `Level`: a string enumeration with `DEBUG`, `INFO`, `WARNING`, `ERROR` and `CRITICAL`, in this order.
- `Event(level, message)`: an immutable value. Two events with the same fields are equal.
- `parse_event(line, line_number=1)`: one line of text to an `Event`. A line is an object with a string `level`, in upper or lower case, and a string `message`. Other fields are ignored.
- `read_events(lines)`: an iterator over the events in an iterable of lines, which are text or bytes in UTF-8. It takes one line when somebody asks for the next event, and no earlier. Blank lines are skipped, but count for the line numbers.
- `EventError`: a `ValueError` with the attribute `line_number`. It is raised for everything that is not an event. Its text names the line and says what is wrong, and never repeats the input, which may be secret. If another exception has shown the problem, it is the cause.
- `summarize(events)`: reads all events once and returns a `Summary`. The memory that it needs must not depend on their number.
- `Summary`: immutable, with `total` and `counts`, a mapping from every `Level` to a number, in the order above and including zeros. Nobody can change `counts`. `str(summary)` is the report: `total=3`, then a line such as `DEBUG=0` for each level.
- `__version__`

## The command

```text
streamforge summary FILE [--output REPORT]
streamforge --version
```

- `python -m streamforge` does the same.
- The report goes to the standard output, or into the file. A file is replaced completely or not at all: if anything goes wrong, an old report stays as it was, and no other file is left behind.
- If the input cannot be read or is wrong, the exit code is 1. The error output is one line with the name of the file and, for a wrong event, the number of the line. No traceback.
- `--version` prints `streamforge 1.0.0`.

## The package

- Name `streamforge`, version `1.0.0`, for Python 3.12 and later, without dependencies.
- It has type annotations that a strict type checker accepts, and says so to its users.
- A `README.md` and a `CHANGELOG.md` with a section `## 1.0.0`.
- Tests in `tests/`, which pass against the installed wheel, without your source folder.

You will change this package four times, and your users will not forgive you if something stops working that you have promised here. So write down only what you want to keep.
