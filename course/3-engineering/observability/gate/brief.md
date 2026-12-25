# Gate: what happened at 14:03?

On 27 November, the shop stopped accepting orders for a while. You were not there, and nobody can look into the servers any more. All that is left is `incident.log`, next to this brief: one JSON object per line, written by several parts of the program.

**1. Two tools.** Logs of an incident are too long to read. Write two functions that work for any log of this kind.

- `unfinished(lines)` finds the operations that have started and never finished. An operation writes a line with the event `started` and later one with `finished`, both with the same `trace_id` and `operation`. The same operation can run several times in one trace, also at the same time; then each `finished` closes the one that started *last*. Return a list of `Operation(trace_id, name, started)`, in the order in which they started. `started` is the text from the field `time`.
- `common_fields(lines)` returns a dict that maps each logger to the set of the fields that *all* of its lines have.

Both ignore lines that are not a JSON object, because files are cut off when they are rotated, and lines without the fields that they need.

**2. The answer.** Use your tools and your eyes, then fill in `ANSWER`:

- `hanging`: the operation that never finished in the requests that failed. The name of the request itself is not an answer.
- `cause`: the operation that made it hang.
- `logger` and `missing_field`: one logger wrote about the cause all the time, but its lines cannot be connected with anything. Which logger is it, and which field, that all other loggers write, would have made the cause obvious? If there are several, any of them will do.

**3. The way there.** Explain in `REASONING`, in at least 150 characters, how the lines lead from the failed requests to the cause, and why the errors that you can see first are not it.

The log also contains warnings and errors that have nothing to do with the incident. That is normal.

Afterwards, answer for yourself: how sure are you about the cause, as a number? What would you have to see to be certain?
