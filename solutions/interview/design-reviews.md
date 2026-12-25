# Reference reviews for DR1 to DR3

Each review has two designs that deserve full credit under stated conditions, with their costs, and one that is tempting and wrong. If your answer is a fourth design, compare it with the workload and the failure modes, not with this text.

## DR1: who owns the source of the lines?

**What is wrong with both as they stand.** Neither checks that a line is an object. Both skip nothing, so an empty line is an error. And both are generators: nothing happens, and no file is opened, before somebody asks for the first event. An error in the path shows up far from the call.

**Acceptable: the caller owns the lines (B).** The function takes any iterable. The command opens the file with `with`; the server passes the lines of its socket. One implementation is tested with plain lists.

- *Cost:* every caller has to close its source, and has to add the name of the file or connection to the error, because the parser does not know it.
- *Early exit:* `break` leaves the file open until the `with` block of the caller ends. That is exactly where it is visible.
- *Tests that count:* a source that records how far it was read, and one that raises in the middle.

**Acceptable: B inside, and a thin function for files on top.** `events_from_path(path)` opens the file and does `yield from read_events(lines)`. It can add the path to the error.

- *Cost:* a second public function. Its generator holds an open file while it is suspended, so callers who stop early need `contextlib.closing`. Say so in its documentation.
- *Choose this* if most callers have a path. For the server, it brings nothing.

**Tempting: A for everything, with an `isinstance` for open files.** One function, and callers do not have to think.

- *Flaw:* who closes the file now depends on what was passed. The socket of the server is closed by a parser that did not open it, or a file stays open that nobody else knows. A second flaw is that `path.open(encoding="utf-8")` raises `UnicodeDecodeError` without a line number, so one wrong byte loses the promise that errors name the line. Read bytes, and decode each line.

## DR2: throughput and limits

**The numbers.** For *n* records, A creates *n* tasks and keeps *n* results before the first one is processed, because the list has to be complete first. B has 5 tasks and at most 8 + 4 + 1 records in memory, whatever *n* is. For an endless source, A never begins.

**What happens on failure.** In A, `gather` raises the first error at once and leaves the other tasks running; nobody owns them any more. In B, the group cancels the others and waits for them. If B is cancelled while the producer waits at a full queue, the group cancels that as well, so no sentinel has to get through.

**Acceptable: B, with order added inside the window.** Give each record a number. A record may only be read if its number is less than the next one to be delivered plus a window *w*. Then at most *w* results wait, and the output is in order.

- *Cost:* one slow record stops the reading after *w* others. That is the price of order, not a bug. Choose *w* from the memory that you have.
- *Tests that count:* a first record that never ends must not lead to more than *w* reads; a cancellation at every possible moment leaves no task.

**Acceptable: A for a small, finite input.** If the contract says "at most 100 records", A is three lines, keeps the order for free, and is easy to read. Use a `TaskGroup` instead of `gather`, so that a failure stops the others.

- *Cost:* the limit must be checked, not assumed. The day somebody passes a file, it breaks.

**Tempting: A with a semaphore.** `async with semaphore: await process(record)` limits how many run at the same time.

- *Flaw:* it limits the wrong thing. All *n* tasks and records still exist and wait for the semaphore, and the source is still read to the end first. The memory is unchanged, and there is no pressure back to the source. It looks bounded in every graph except the one for memory.

## DR3: static types are not a check

**What `cast` does.** Nothing at run time. It tells the type checker to believe you. In A, `parse_a("[1, 2]")` returns a list that every annotation calls an `EventA`. A `TypedDict` is a plain `dict`, so unknown keys are there, but reading them is a type error.

**Acceptable: B, a value with separate extensions.** The parser checks that the text is an object, that `id` is a `str`, and that `type(attempt) is int`, because `isinstance(True, int)` holds. Everything else goes into `MappingProxyType(dict(rest))`.

- *Cost:* one object and one copy per event, and `extensions` is only frozen at the top. A list inside can still be changed. Either document that, or freeze it completely and pay for it.
- *Migration:* a new required field breaks old senders. Add it with a default first, and make it required after all have been updated.

**Acceptable: check once, and keep the mapping.** A function with the return type `TypeIs[EventA]`, or `TypeGuard` before 3.13, checks the shape, and then the dictionary itself travels on. Plugins get everything without a second structure.

- *Cost:* whoever holds the dictionary can change it, also the parts that were checked. Good inside of one component, bad as a public interface.
- *Choose this* if the mapping comes from your own code and was validated already. Then even A is honest.

**Tempting: a dataclass, "because then the types are checked".** `EventB(**decoded)` looks like validation.

- *Flaw:* annotations of a dataclass are not checked at run time. `EventB(id=5, attempt="x")` succeeds. Unknown fields raise a `TypeError` that names a Python function and not the field of the message, and the next version of the format takes the service down.
