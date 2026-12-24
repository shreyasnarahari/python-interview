# Reference investigation

## Baseline and hypothesis

The baseline, `parse_slow`, strictly parses each line but retains every parsed integer in a per-key list before computing totals. The target behavior is aggregation only; retaining the history is unnecessary.

**Hypothesis:** accumulating each total immediately will preserve output and error behavior while reducing peak Python allocations from O(record count) to O(key count). It may not reduce CPU time because both implementations still execute the same strict parsing loop.

The candidate was `parse_fast`: replace `dict[str, list[int]]` with `dict[str, int]` and update each total in the single existing pass.

## Method

Command run from the repository root:

`uv run --python 3.15 --no-sync python tools/run_benchmarks.py`

The benchmark generated 30,000 lines across 64 keys, with values determined by each line index. It used five timed samples per implementation after a warm-up, checked the complete result after every call, and measured allocation peaks in separate `tracemalloc` runs. Input generation happened before allocation tracing, so the recorded peaks describe parser work rather than construction of the shared input list.

Environment: CPython 3.12.15, GCC build, Linux x86-64 under WSL2. These are local measurements, not portable performance guarantees. The complete unrounded samples are in `benchmark-results/latest.json` after running the command.

## Results

| Implementation | Median seconds | Best seconds | Peak traced bytes |
| --- | ---: | ---: | ---: |
| `parse_slow` | 0.020487658 | 0.019880932 | 671,521 |
| `parse_fast` | 0.020569610 | 0.019430192 | 7,002 |

The baseline/fast peak ratio was 95.90, so the candidate reduced measured peak allocations by approximately 99%. This supports the memory hypothesis: the slow implementation keeps per-value integers and list storage alive, while the fast one retains only the totals.

The median speedup ratio was 0.996. In other words, the candidate's median was about 0.4% slower in this run. The samples also show run-to-run variation. **No CPU-time improvement is claimed.**

Correctness evidence includes exact equality on generated inputs, duplicate keys, negative values, CRLF/LF handling, malformed-line errors with identical messages, and Hypothesis-generated comparisons against an independent aggregation loop. Tests intentionally assert no timing threshold.

## Decision and rejected alternatives

**Accept for memory:** adopt one-pass aggregation when peak allocation matters. Its asymptotic additional storage is O(distinct keys), rather than O(records), and behavior is covered by equivalence tests.

**Reject as a CPU optimization:** do not sell this change as a runtime speedup. The measured median does not demonstrate one. A future CPU claim needs a new profile and a benchmark on the target workload.

**Reject native summation of the retained lists:** moving only the final `sum` into a native helper would leave the allocation-heavy lists and integers in place. It therefore misses the measured memory bottleneck while adding native-boundary and distribution complexity. Removing retention is the evidence-supported change.

## Next investigation

Profile strict line parsing before attempting further CPU work. Vary key cardinality and use a generator input to verify the memory model independently of the benchmark's reusable list. Any new candidate must preserve the same error contract and report a distribution rather than a single best sample.
