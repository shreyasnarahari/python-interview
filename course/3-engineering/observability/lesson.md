# Observability

After this unit you can write logs that answer questions which nobody asked when the code was written, without writing down what must stay secret. You can also read such a log and find the cause of an incident.

Statements describe the standard library unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

A log line is a message to somebody who cannot ask you anything. They have a problem, thousands of lines, and one question: *which of these lines belong together, and what happened there?* A good line therefore has three parts:

1. **What happened**, as a fixed text: `payment failed`. A fixed text can be counted and searched.
2. **To which piece of work it belongs:** a request ID, a job ID, a step. That is the *context*.
3. **The details**, as fields with names: `attempt=3`, `duration_ms=120`.

In Python, a log call creates a `LogRecord`. The *logger* decides by its level whether to go on. Then the record goes to the *handlers* of this logger and of all its parents, up to the root. A handler decides where the record goes, and its *formatter* decides what it looks like. A library only gets a logger with its own name and logs to it. The *application* decides about handlers and formats, once, at the start.

The context comes from `contextvars`. A `ContextVar` has one value for each task. The code at the top sets it, and a formatter or filter reads it much later, without anybody passing it through all the functions in between.

```python verified
import logging
from contextvars import ContextVar
from io import StringIO

job: ContextVar[str] = ContextVar("job", default="-")

class WithJob(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return f"[{job.get()}] {super().format(record)}"

stream = StringIO()
handler = logging.StreamHandler(stream)
handler.setFormatter(WithJob("%(name)s: %(message)s"))
logging.getLogger("shop").addHandler(handler)

def load() -> None:  # knows nothing about jobs
    logging.getLogger("shop.storage").warning("cache is empty")

token = job.set("import-7")
try:
    load()
finally:
    job.reset(token)
load()
assert stream.getvalue().splitlines() == [
    "[import-7] shop.storage: cache is empty",
    "[-] shop.storage: cache is empty",
]
```

`reset(token)` restores the value that was there before, also if that was not the default. From 3.14, a token works in a `with` statement and resets itself [claim:contextvars.token.with-statement]. On older versions, write `try` and `finally`.

## Where the model stops

**The context belongs to the place where the code runs**, not to the record. A formatter that reads a `ContextVar` is right only as long as it runs in the same task as the log call. As soon as another thread does the writing, it reads the context of *that* thread. Values that the line needs must then be put into the record while the log call is still running.

**A `ContextVar` is not reset by itself.** At the end of a task, its copy of the context disappears. But if one task handles many pieces of work, one after the other, a value stays until somebody changes it. The next piece of work inherits it, and the log confidently names the wrong one. A wrong ID is worse than none.

**Logs are copied.** They go to files, to other systems, into bug reports and chats. What has been logged cannot be taken back. So a password in a log is not a small mistake, and hiding it later does not help.

**Many lines are not much information.** Every request that logs "started" but not its ID costs money and answers nothing.

## Worked examples

### Fails: the secret comes in through the back door

This code hides the password, as it should. It still ends up in the log.

```python verified
def describe(fields: dict[str, str], error: Exception) -> str:
    shown = {name: "***" if name == "password" else value for name, value in fields.items()}
    return f"login failed {shown}: {error}"

def login(user: str, password: str) -> None:
    raise ConnectionError(f"cannot open ldap://{user}:{password}@directory")

try:
    login("ada", "hunter2")
except ConnectionError as error:
    line = describe({"user": "ada", "password": "hunter2"}, error)
assert "'password': '***'" in line
assert "hunter2" in line  # in the text of the error
```

The name of a field tells you which *value* is secret. That value can appear anywhere: in the message, in the error of a library, in a URL. If you know it, replace it everywhere in the line. Begin with the longest secret, because a short one can be a part of a long one, and then the rest of the long one would remain.

The better protection is to log nothing that you have not thought about. Do not write whole objects, request bodies or lists. Write their type and size. `<list of 3>` is often all that somebody needs.

### Leave the formatting to logging

```python verified
import logging

class Expensive:
    calls = 0

    def __str__(self) -> str:
        Expensive.calls += 1
        return "a long report"

logger = logging.getLogger("lesson.formatting")
logger.setLevel(logging.WARNING)
logger.propagate = False

logger.debug("state: %s", Expensive())
assert Expensive.calls == 0   # the level is off, so nothing was formatted
logger.debug(f"state: {Expensive()}")
assert Expensive.calls == 1   # the f-string was built before the call
```

There is a second reason. With `"user %s logged in"`, all lines have the same template, and tools can group them. With an f-string, every line is a text of its own.

If the text itself comes from outside, never use it as the template. `logger.info(text)` is fine only as long as there are no arguments. `logger.info("%s", text)` always is.

### Errors

Inside of an `except` block, `logger.exception("record failed")` writes the message with the level ERROR and adds the traceback. Log an error *once*, at the place where it is handled. If every level logs and raises again, one failure looks like five.

```python verified
import logging
from io import StringIO

stream = StringIO()
logger = logging.getLogger("lesson.errors")
logger.addHandler(logging.StreamHandler(stream))
logger.propagate = False

def convert(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        logger.exception("cannot convert a value of length %d", len(text))
        return 0

assert convert("x" * 5000) == 0
first, *rest = stream.getvalue().splitlines()
assert first == "cannot convert a value of length 5000"
assert rest[-1].startswith("ValueError: invalid literal for int()")
assert "xxxx" in rest[-1]  # and the error message contains the data after all
```

The last line shows the back door again: many exceptions quote the data that they complain about.

### Reading an incident

Do not start with the errors. On a normal day, a log is full of errors that everybody is used to. Start with **the pieces of work that failed**, and compare them with some that did not:

1. What is the last line of each failed piece of work? What should have come next?
2. What has *started* and never *finished*? Things that are missing do not catch the eye, so let a program look for them.
3. When did the first failure begin? What else began shortly before that?
4. Which lines cannot be connected to any piece of work? They may be the most important ones.

```python verified
lines = [
    ("job-1", "download", "started"),
    ("job-2", "download", "started"),
    ("job-1", "download", "finished"),
    ("job-1", "resize", "started"),
    ("job-2", "download", "failed"),
]
last: dict[str, tuple[str, str]] = {}
for job, step, event in lines:
    last[job] = (step, event)
assert last == {"job-1": ("resize", "started"), "job-2": ("download", "failed")}
```

Then write down what you would have needed to see it at once, and add that to the code. This is how good logs come about: each incident pays for one field.

## Edge cases

- **Handlers in another thread.** `QueueHandler` puts records into a queue, and a `QueueListener` hands them to the real handlers in a thread of its own. The program no longer waits for slow disks. But filters and formatters of the real handlers now run in that thread. From 3.14, the listener can be used in a `with` statement [claim:logging.queue-listener.with-statement]. Do not forget to stop it, or the last lines are lost.
- **Extra attributes.** `extra={"size": 3}` sets attributes of the record. Names that a record already has, such as `name` or `message`, raise `KeyError`.
- **Filters** may change a record. A filter on a logger sees only records that were logged with *this* logger, not those of its children. A filter on a handler sees everything that the handler gets.
- **Logging must not break the program.** If formatting fails, `logging` prints the problem to stderr and goes on. Your own formatter gets odd data as well: objects without a length, a `__str__` that raises, the wrong number of arguments.
- **One line for each record.** A message can contain line breaks. In JSON they are escaped. In plain text, a value from outside could forge a whole line.
- **Time zones.** Write UTC with an offset. `datetime.fromtimestamp(record.created, UTC)` gives you that.
- **Durations** come from `time.perf_counter()`. The time of day can jump.
- **`logging.basicConfig()`** does nothing if the root logger already has a handler. Never call it in a library.

## When not to use it

- **To count things or measure latency:** use metrics (ecosystem). Counting log lines works until somebody changes a text or the level.
- **To follow one request through several services:** use tracing, for example OpenTelemetry (ecosystem). It does what you do here with `trace_id`, with a standard format.
- **As a record for auditors or invoices:** logs can be lost or repeated. Write such facts into a database, in the same transaction.
- **For the output of a command:** what the user asked for goes to stdout with `print`.

## Sources

- [Logging HOWTO](https://docs.python.org/3/howto/logging.html) and [logging cookbook](https://docs.python.org/3/howto/logging-cookbook.html), in particular "Dealing with handlers that block"
- [contextvars](https://docs.python.org/3/library/contextvars.html)
- [OWASP: logging cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html): what not to log
- [OpenTelemetry for Python](https://opentelemetry.io/docs/languages/python/)
