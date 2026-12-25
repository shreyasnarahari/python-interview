# For the reviewer

You need about 45 minutes. The contract has checked what the package does. You find out whether the author knows *why* it does so. Read `DEFENCE.md` first, then the difference to 2.0, and only then ask.

For each question, a good answer refers to a line of code, a test, or a number. "It is best practice" is not an answer.

## Ask these

1. **Show me the test that would fail if somebody turned the order of filter and plugins around.** Why does the order matter? What can a plugin that was written for 2.0 do to an event?
2. **A line has `"time": 1735080000`. What happens, with and without `--since`?** Why is this not an error in both cases? Who would have complained?
3. **Why is 2.1 not 3.0?** `Event` has a new field. Who could notice? What if somebody unpacks an event, compares two of them, or has saved one with `pickle`?
4. **The file has 50 million lines, and the disk is full.** Follow the report from the first line to the end. What is in memory? What is left on the disk?
5. **Press Ctrl+C in the middle of a run with `--output`.** What does the user see, and what is in the report file?
6. **What have you decided not to do?** Name something that the request suggests and that you have left out. Would you decide the same for ten times as many users?

## Then change something

Give the author one of these, and ten minutes to explain, without writing it, what would change and what would break:

- times in the local time zone of the server are allowed after all;
- the summary has to be per hour;
- the file is still being written while it is read.

## Your verdict

Score each dimension of the rubric as `not demonstrated`, `partial` or `demonstrated`. The defence is passed if all are demonstrated. For every other score, write one sentence that says what is missing, so that the author can come back with it.

| Dimension | Look for | A warning sign |
|---|---|---|
| Interface and invariants | what a time means is decided in one place | naive and aware times meet somewhere |
| Correctness under failure | wrong lines, wrong options, interruption | an error that turns into a smaller number |
| Resources | one event at a time, files closed | a list of events, "just for now" |
| Types and maintainability | the option is part of the types | `Any`, or a flag that is passed through five functions |
| Verification | a test for each promise, and one for each trap | tests that repeat the code |
| Observability | errors name the line and the reason | the content of a line in a message |
| Packaging | the wheel is tested, not the folder | it works on this machine |
| Evolution | old clients and old plugins are run | "nobody does that" |
| Judgment | rejected designs with reasons and costs | only one design was ever considered |
