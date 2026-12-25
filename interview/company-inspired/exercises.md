# Original company-inspired scenarios

**Originality and provenance:** every exercise in this directory is original material written for this curriculum. The scenarios are inspired by common engineering problem themes; they are **not actual, sourced, leaked, recalled, or employer-endorsed interview questions**. No named employer is associated with any prompt. They are organized by technical theme, not by company.

Each scenario has a small prototype that you can run, with a contract that tests it. `uv run python tools/learn.py practice` lists them, and `practice <name>` creates your copy and tests it. The contract covers what code can check. The rubric below each scenario covers the rest.

These are transfer exercises, not question-bank shortcuts. Build the requested small prototype and tests; a system-design speech without Python evidence does not pass. Interview work still does not substitute for the linked units and releases.

## Large-scale data

### CI1 — Exact top-K with bounded memory and adversarial skew

**Competency:** [Stage 1 / Iteration](../../course/1-semantics/iteration/); [Stage 5 / Performance investigation](../../course/5-cpython/performance-investigation/)

**Prerequisite evidence:** [streamforge 1.0](../../system/1.0/brief.md), including lazy-consumption and bounded-memory tests.

An 800 GB stream contains 64-bit integer keys. Produce the 10,000 most frequent keys, ordered by descending count and then ascending key. Exact counts are required, input order is arbitrary, the source can be read once, local temporary files are allowed, and retained RAM must stay below 4 GB. A uniform hash distribution is not guaranteed: one test has 80% of keys in one spill partition and another has all distinct keys.

**Prototype:** [`top-keys`](../scenarios/top-keys/starter.py). It has a limit on the number of counters in memory, so that you can test the bound at a small scale.

Specify spill format, write-buffer ownership, per-partition aggregation, final selection, and cleanup after failure. You may use external partitioning, sorted runs, or another exact method, but explain its worst case and any additional repartition pass. A probabilistic heavy-hitter sketch cannot satisfy the exact contract unless you add a verification strategy and account for its input-pass requirements.

**Expected evidence / rubric (5 points):** one for exact counts and tie ordering on a small reference comparison; one for a memory argument covering buffers, counters, final results, and adversarial skew; one for temporary-resource cleanup and partial-failure behavior; one for tests with one-shot input, `k = 0`, empty input, hot keys, and all-distinct keys; and one for scaled measurements with interpreter/environment details rather than an unmeasured “big-O is enough” claim.

## Low-latency

### CI2 — Atomic updates to a priority-ordered rule classifier

**Competency:** [Stage 4 / Threads and races](../../course/4-concurrency/threads-and-races/); [Stage 5 / Performance investigation](../../course/5-cpython/performance-investigation/)

**Prerequisite evidence:** the gate of the threading unit and a completed profiling/benchmarking gate from the linked modules.

The gate of the threading unit replaces one set of rules under readers. Here, the constraints are harder. A classifier serves 2,000 tenants, each with a priority-ordered list of trusted regular expressions. It returns the label of the first match. All tenants together make 20,000 requests per second, with a 2 ms p99 target. New rules arrive from several servers, with a version number. They can overtake each other on the way, and some lists take a hundred times as long to compile as others. A request may use a complete old or a complete new list, but never a mixture; up to five seconds of staleness is allowed.

**Prototype:** [`rules-for-tenants`](../scenarios/rules-for-tenants/starter.py).

Analyze immutable snapshots, lock hold time, compiler-failure behavior, in-flight requests, and a pathological expression with excessive backtracking. Python 3.12's `re` does not provide a general per-match timeout, so do not invent one; propose isolation or rule-acceptance controls if that failure is in scope. Explain why an old update that compiles slowly must not replace a newer one, and where exactly that is decided. Build a reproducible hot-path benchmark. Do not claim the p99 target from a laptop microbenchmark alone.

**Expected evidence / rubric (5 points):** one for atomic snapshot behavior and correct first-match semantics; one for compilation/error ownership that keeps the prior snapshot usable; one for synchronization analysis under concurrent reads and replacement; one for deterministic tests with reader/updater gates and no partial states; and one for repeated latency distributions and a candid explanation of which production p99/failure claims remain unproven.

## Infrastructure

### CI3 — Bounded ingestion under timeout, retry, and cancellation

**Competency:** [Stage 4 / Cancellation under load](../../course/4-concurrency/cancellation-under-load/); [Stage 3 / Observability](../../course/3-engineering/observability/)

**Prerequisite evidence:** [streamforge 1.1](../../system/1.1/brief.md), including producer failure, attempt timeout, retry-delay cancellation, and no-leaked-task tests.

The gate of `cancellation-under-load` handles 100,000 independent jobs. Here, they are not independent: the jobs of one customer build on each other, so they have to run one after the other, in the order of the source. Different customers run side by side, with at most 32 calls in flight and at most 128 jobs in memory. If a job fails for good, the later jobs of the same customer are skipped and reported, and all others go on. The source has no end. Logs contain operation ID, job ID, and attempt, never payloads. Duplicate delivery is possible.

**Prototype:** [`ordered-customers`](../scenarios/ordered-customers/starter.py). Retries are left out there, because the gate has covered them.

Define where jitter for retries would be injected so that tests are deterministic, and what a retry means for the customers that wait. Explain how job IDs support idempotent behavior: “exactly once” cannot be established by retries alone, so state what the remote side has to guarantee. Say what happens when one customer sends more than all others together.

**Expected evidence / rubric (5 points):** one for enforced bounds in memory and in flight, and why these are two limits; one for order per customer without holding back others; one for failure, source errors and outer cancellation with no leaked tasks; one for safe contextual logs and explicit duplicate/idempotency semantics; and one for deterministic tests that cover saturation, a slow customer, a failing customer, and cancellation at every moment.

## Product systems

### CI4 — Versioned preference updates with stale-write protection

**Competency:** [Stage 1 / Equality and hashing](../../course/1-semantics/equality-and-hashing/); [Stage 3 / Typing](../../course/3-engineering/typing/); [Stage 3 / Testing and debugging](../../course/3-engineering/testing-and-debugging/)

**Prerequisite evidence:** [streamforge 1.0](../../system/1.0/brief.md) parsing/failure tests or an equivalent typed runtime-boundary gate.

A product accepts two preference payload versions. Version 1 has `user_id`, `email_enabled`, and `revision`; version 2 replaces `email_enabled` with a `channels` object containing `email` and `sms`. Both require a nonempty string user ID, boolean channel values, and an integer revision greater than or equal to zero (`bool` is not an integer for this contract). Unknown fields are ignored for forward compatibility. Normalize both versions into one immutable state.

**Prototype:** [`preferences`](../scenarios/preferences/starter.py). Its docstring has the exact rules for errors and conflicts.

A higher revision applies. A lower revision is a stale no-op returning `current`. Reapplying the same revision with the same normalized state is an idempotent no-op; the same revision with different channel values raises `ConflictError`. A version-1 update maps missing SMS to `False`. Runtime errors must identify the field path without echoing the full payload. Keep parsing/reducing separate from storage, then explain which compare-and-swap or transaction is needed to preserve these rules under concurrent writers.

**Expected evidence / rubric (5 points):** one for exact runtime validation and normalization of both versions; one for immutable stale/duplicate/conflict semantics; one for field-path errors and static types that do not use `cast` as validation; one for tests covering mixed-version sequences, retries, stale updates, conflicts, `bool` revisions, and unknown fields; and one for a storage-level atomicity analysis that does not claim an in-memory reducer solves distributed concurrency.
