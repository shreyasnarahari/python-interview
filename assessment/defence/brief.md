# The final defence: streamforge 2.1

You have shipped 2.0. Now a change request arrives. Ship it, and then defend what you have done.

> **From:** operations
>
> We want to know what happened *last night*, not since the beginning of the file. Most of our services write a field `time` into each line, such as `"time": "2026-12-24T23:10:05+01:00"`. Please let `summary` count only the events between two times.
>
> Some old services write `time` as well, but as a number, or without a time zone. We cannot change them. Reading their files has to go on working as it does today.
>
> Two teams have written plugins for 2.0. They will not touch them this year.

## What must hold

1. `Event` has a third field, `time`: a `datetime` with a time zone, or `None`, which is the default.
2. `read_events(lines, *, times=False)`. Without `times`, everything is as in 2.0, and `time` stays `None`. With `times=True`, each line needs a `time`: a string in ISO 8601 with a time zone. Anything else is an `EventError` like any other. `Event.parse` gets the same option.
3. `streamforge summary FILE --since TIME --until TIME` counts the events from the first moment on, and before the second one. Either option can be left out. If one of them is there, lines without a correct time are an error, as described in 1.0. A wrong `TIME` in the command is a mistake in using it: exit code 2, and a message that names it.
4. `--since` works together with `--plugin`, also with plugins that were written for 2.0. Look at what such a plugin may do with an event.
5. Clients of all earlier releases go on working, apart from what 2.0 has announced. Memory does not depend on the size of the file.
6. Version `2.1.0`, with a section in the change log, types, and tests of your own that pass against the wheel.

## The defence

Write `DEFENCE.md` in the project. It has one section for each dimension of the [project rubric](../../docs/assessment-rubrics.md#project-rubric), with exactly these headings, and at least 40 words in each. Point to code and tests by name; an assertion without evidence does not count.

```text
## Interface and invariants      ## Verification
## Correctness under failure     ## Observability
## Resources                     ## Packaging
## Types and maintainability     ## Evolution
                                 ## Judgment
```

"Judgment" names at least two designs that you have rejected, and why.

## How it is judged

`uv run python tools/learn.py ship defence` begins, and later tests, your work. Code checks the points above. For the rest, give your project and [review-guide.md](review-guide.md) to somebody else, best to a person who has not seen it before. You have passed when both are satisfied.
