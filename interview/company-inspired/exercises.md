# Original company-inspired scenarios

**Originality and provenance:** every exercise in this directory is original material written for this curriculum. The scenarios are inspired by common engineering problem themes; they are **not actual, sourced, leaked, recalled, or employer-endorsed interview questions**. No named employer is associated with any prompt. They are organized by technical theme, not by company.

These are transfer exercises, not question-bank shortcuts. Build the requested small prototype and tests; a system-design speech without Python evidence does not pass. Interview work still does not substitute for the linked projects.

## Large-scale data

### CI1 — Exact top-K with bounded memory and adversarial skew

**Competency:** [Stage 2 / Iterators, generators, and streaming](../../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md); [Stage 5 / Profiling and benchmarking](../../curriculum/05-cpython-and-performance/04-profiling-and-benchmarking/README.md)

**Prerequisite evidence:** [Project 1](../../projects/01-streaming-cli/README.md), including lazy-consumption and bounded-memory tests.

An 800 GB stream contains 64-bit integer keys. Produce the 10,000 most frequent keys, ordered by descending count and then ascending key. Exact counts are required, input order is arbitrary, the source can be read once, local temporary files are allowed, and retained RAM must stay below 4 GB. A uniform hash distribution is not guaranteed: one test has 80% of keys in one spill partition and another has all distinct keys.

Prototype this contract at small scale:

```python illustrative
from collections.abc import Iterable
from pathlib import Path


def exact_top_k(keys: Iterable[int], k: int, scratch: Path) -> list[tuple[int, int]]:
    """Return (key, count) pairs without retaining the whole input in RAM."""
```

Specify spill format, write-buffer ownership, per-partition aggregation, final selection, and cleanup after failure. You may use external partitioning, sorted runs, or another exact method, but explain its worst case and any additional repartition pass. A probabilistic heavy-hitter sketch cannot satisfy the exact contract unless you add a verification strategy and account for its input-pass requirements.

**Expected evidence / rubric (5 points):** one for exact counts and tie ordering on a small reference comparison; one for a memory argument covering buffers, counters, final results, and adversarial skew; one for temporary-resource cleanup and partial-failure behavior; one for tests with one-shot input, `k = 0`, empty input, hot keys, and all-distinct keys; and one for scaled measurements with interpreter/environment details rather than an unmeasured “big-O is enough” claim.

## Low-latency

### CI2 — Atomic updates to a priority-ordered rule classifier

**Competency:** [Stage 4 / Threading and synchronization](../../curriculum/04-concurrency-and-async/01-threading-and-synchronization/README.md); [Stage 5 / Profiling and benchmarking](../../curriculum/05-cpython-and-performance/04-profiling-and-benchmarking/README.md)

**Prerequisite evidence:** the threading mastery gate and a completed profiling/benchmarking gate from the linked modules.

A classifier evaluates trusted, priority-ordered regular expressions against request text and returns the first matching rule's label. It serves 20,000 requests/second with a 2 ms p99 target. A new rule list arrives every 30 seconds. A request may use a complete old snapshot or a complete new snapshot, but never a partially compiled/mutated list; up to five seconds of staleness is allowed. Rule compilation is expensive and must not occur per request.

Use this as the behavioral API, then choose the synchronization and ownership design:

```python illustrative
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    label: str


class Classifier:
    def classify(self, text: str, /) -> str | None: ...
    def replace_rules(self, rules: Sequence[Rule]) -> None: ...
```

Analyze immutable snapshots, lock hold time, compiler-failure behavior, in-flight requests, and a pathological expression with excessive backtracking. Python 3.12's `re` does not provide a general per-match timeout, so do not invent one; propose isolation or rule-acceptance controls if that failure is in scope. Build a deterministic concurrent-update test and a reproducible hot-path benchmark. Do not claim the p99 target from a laptop microbenchmark alone.

**Expected evidence / rubric (5 points):** one for atomic snapshot behavior and correct first-match semantics; one for compilation/error ownership that keeps the prior snapshot usable; one for synchronization analysis under concurrent reads and replacement; one for deterministic tests with reader/updater gates and no partial states; and one for repeated latency distributions and a candid explanation of which production p99/failure claims remain unproven.

## Infrastructure

### CI3 — Bounded ingestion under timeout, retry, and cancellation

**Competency:** [Stage 4 / Cancellation, backpressure, and context](../../curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/README.md); [Stage 3 / Logging and observability](../../curriculum/03-engineering/02-logging-observability/README.md)

**Prerequisite evidence:** [Project 2](../../projects/02-resilient-async-pipeline/README.md), including producer failure, attempt timeout, retry-delay cancellation, and no-leaked-task tests.

Extend the ingestion model to 100,000 jobs with at most 32 in-flight transport operations and a queue capacity of 128. Each attempt has a 250 ms timeout. Only `TransientTransportError` is retryable, with at most three attempts and cancellable jittered delay. A permanent failure cancels the whole batch; outer cancellation waits for source and worker cleanup. Logs contain operation ID, job ID, and attempt, never payloads. Duplicate transport delivery is possible.

```python illustrative
from collections.abc import AsyncIterable


async def ingest(jobs: AsyncIterable[Job], transport: Transport) -> None:
    """Enforce bounded execution and the stated failure/cancellation contract."""
```

Implement the small prototype against a controllable fake transport. Define where jitter is injected so tests are deterministic, how attempt timing interacts with retry delay, and how job IDs support idempotent transport behavior. “Exactly once” cannot be established by retries alone: state the deduplication/idempotency contract required at the remote boundary. Explain whether results are retained and how that affects the memory bound.

**Expected evidence / rubric (5 points):** one for enforced queue and in-flight bounds; one for correct timeout/retry classification and deterministic jitter; one for fail-fast and outer-cancellation cleanup with no leaked tasks or hanging sentinel writes; one for safe contextual logs and explicit duplicate/idempotency semantics; and one for deterministic fake-transport tests covering saturation, permanent failure during blocked production, timeout, cancellation during delay, and duplicates.

## Product systems

### CI4 — Versioned preference updates with stale-write protection

**Competency:** [Stage 1 / Data structures, equality, and hashing](../../curriculum/01-language-semantics/04-data-structures-equality-hashing/README.md); [Stage 3 / Advanced static typing](../../curriculum/03-engineering/03-advanced-static-typing/README.md); [Stage 3 / Testing and debugging](../../curriculum/03-engineering/01-testing-debugging/README.md)

**Prerequisite evidence:** [Project 1](../../projects/01-streaming-cli/README.md) parsing/failure tests or an equivalent typed runtime-boundary gate.

A product accepts two preference payload versions. Version 1 has `user_id`, `email_enabled`, and `revision`; version 2 replaces `email_enabled` with a `channels` object containing `email` and `sms`. Both require a nonempty string user ID, boolean channel values, and an integer revision greater than or equal to zero (`bool` is not an integer for this contract). Unknown fields are ignored for forward compatibility. Normalize both versions into one immutable state.

```python illustrative
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class PreferenceState:
    user_id: str
    email: bool
    sms: bool
    revision: int


def apply_update(
    current: PreferenceState | None,
    payload: Mapping[str, object],
) -> PreferenceState:
    """Validate, normalize, and apply the revision/conflict rules."""
```

A higher revision applies. A lower revision is a stale no-op returning `current`. Reapplying the same revision with the same normalized state is an idempotent no-op; the same revision with different channel values raises `ConflictError`. A version-1 update maps missing SMS to `False`. Runtime errors must identify the field path without echoing the full payload. Keep parsing/reducing separate from storage, then explain which compare-and-swap or transaction is needed to preserve these rules under concurrent writers.

**Expected evidence / rubric (5 points):** one for exact runtime validation and normalization of both versions; one for immutable stale/duplicate/conflict semantics; one for field-path errors and static types that do not use `cast` as validation; one for tests covering mixed-version sequences, retries, stale updates, conflicts, `bool` revisions, and unknown fields; and one for a storage-level atomicity analysis that does not claim an in-memory reducer solves distributed concurrency.
