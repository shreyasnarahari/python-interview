# Reference reviews for CI1 to CI4

The runnable references are in `scenarios/`. This text is about the choice behind them: two designs that are acceptable, with their costs, and one that is tempting and wrong.

## CI1: exact top-K

**Acceptable: partition by hash, and repeat for parts that are too large.** This is `top-keys.py`. Count until the memory is full, write the counters into 16 files by a hash of the key, go on. Each part is finished alone.

- *Memory:* the counters, one write buffer per part, and *k* results. With 4 GB and about 100 bytes for a counter in Python, some 30 million counters fit, with room to spare.
- *Worst case:* all keys different. 800 GB are written once and read once per level; two levels are enough for 16 × 16 × 30 million different keys. A hot key costs nothing, because it is one counter.
- *Cost:* a second pass over the disk, and the hash has to change from level to level. If it does not, a full part stays full for ever.

**Acceptable: sorted runs and a merge.** Sort the counters each time the memory is full, write a run, and merge all runs with `heapq.merge`, adding up equal keys that now stand next to each other.

- *Cost:* sorting, and one open file per run. With 800 GB there may be more runs than the system allows open files, so you need merges in several stages.
- *Advantage:* the distribution of the keys does not matter at all.

**Tempting: a probabilistic sketch**, such as Misra-Gries or Count-Min, with a few megabytes.

- *Flaw:* its counts are estimates, and the task says exact. It can find *candidates*, and a second pass over the input could count these exactly. But the input can be read only once. The other tempting version is `key % 16` as the hash: the test with 80 % of the keys in one part is made for it.

## CI2: rules that are replaced while they are used

**Acceptable: an immutable set of rules, replaced as a whole.** This is `rules-for-tenants.py`. Readers take the reference once and need no lock. Writers compile without a lock, and hold one for the decision "is mine newer?" together with the replacement.

- *Cost:* for a moment, old and new rules are both in memory. Requests that have begun finish with the old ones, which the task allows.
- *What is not solved:* a pattern that needs seconds for a hostile text. `re` has no time limit. Review patterns before you accept them, test them against a time budget in another process, or use an engine without backtracking.

**Acceptable: one thread that applies all updates.** Updates go into a queue, and only this thread writes. No version can overtake another in the middle of its work.

- *Cost:* a slow compilation delays the updates of all tenants, and `update()` can no longer answer. Five seconds of staleness are allowed, so this may be fine. Measure the slowest rule set.

**Tempting: a lock around `classify()` and `update()`.** Obviously correct, and quick to write.

- *Flaw:* every request waits while somebody compiles. At 20,000 requests per second, a compilation of 100 ms builds a queue of 2,000. A read-write lock only makes it rarer. A second tempting version checks the version before compiling and not again after it: an old update that was slow then replaces a newer one.

*About the 2 ms:* a benchmark on a laptop shows the time of the function. The p99 of a service also contains the queue, the garbage collector and the neighbors. Say so.

## CI3: in order for each customer

**Acceptable: a task for each customer with work.** This is `ordered-customers.py`. Two limits: a place for each job in memory, and a right to run.

- *Cost:* a task and a queue for each active customer. The window bounds both.
- *Order of the two limits:* a job that waits for the job before it holds a place, but no right to run. If it held both, slow customers would block the others.

**Acceptable: a fixed number of workers, with customers assigned by a hash.** Each worker has a queue and handles one job at a time, so the order is free.

- *Cost:* customers who share a worker with a slow one have to wait, although other workers are idle. It is still the right choice across several machines, because the assignment needs no coordination. That is how partitions of a message log work.

**Tempting: one lock for each customer.** `async with locks[job.customer]: await handle(job)`, with one task per job.

- *Flaw:* it seems to work, because asyncio locks are fair. But the order then depends on the order in which tasks *start to wait*, and any `await` before the lock can change it. The dictionary of locks grows for ever, and removing a lock while somebody waits for it creates a second one.

*Exactly once:* no retry can guarantee it. The other side has to remember the number of a job together with its effect, in one transaction, and ignore the second delivery.

## CI4: preferences with versions

**Acceptable: normalize, then decide, then write with a condition.** This is `preferences.py`, plus `UPDATE ... WHERE revision < ?` in the database.

- *Cost:* the rule "a higher revision wins" exists twice, in Python and in SQL. A test has to run both on the same cases.
- *If the update changes no row,* somebody was faster: read again, and apply the function again.

**Acceptable: a transaction with a row lock.** `SELECT ... FOR UPDATE`, apply the function, write, commit. The rule exists only once.

- *Cost:* writers of the same user wait for each other, and a transaction that hangs holds the lock. For preferences, that hardly matters.

**Tempting: read, apply, write, without either.** All unit tests pass.

- *Flaw:* two servers read revision 4. One writes 6, and then the other writes 5. The function was right both times, and the user has lost an update. A pure function cannot protect storage that it does not see. The second trap is `isinstance(revision, int)`, which accepts `True`.
