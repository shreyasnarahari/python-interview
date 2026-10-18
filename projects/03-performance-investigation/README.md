# Project 3 — Performance investigation

Optimize a streaming aggregation parser without changing its observable behavior. This project evaluates the investigation, not a universal claim that one implementation is always faster.

## Contract

- Accept an iterable of `key=value` lines and sum values by key in one pass.
- Preserve strict parsing, line-numbered errors, duplicate-key behavior, and output equality.
- Compare against the intentionally allocation-heavy `parse_slow` baseline.
- Generate representative input deterministically, warm up each implementation, collect repeated `perf_counter` samples, and check correctness on every run.
- Measure Python allocation peaks separately with `tracemalloc`; do not mix memory instrumentation into timing samples.
- Record interpreter and platform metadata. Never put a wall-clock speedup threshold in the unit tests.

## Run the investigation

From the repository root, run `uv run python tools/run_benchmarks.py`. The command writes `benchmark-results/latest.json`, which is intentionally ignored by Git. Use `--records`, `--keys`, and `--repeats` to explore other workloads.

Run reference tests with `uv run pytest projects/03-performance-investigation/solution/tests`. The learner starts in `starter/parser_starter.py`; exercise tests are excluded from the default reference-test run.

## Required evidence

Write an investigation containing a baseline, a falsifiable bottleneck hypothesis, before/after distributions, correctness evidence, memory measurements, and at least one rejected optimization with a reason. `solution/investigation.md` is the reference report generated from an actual run.

## Mastery extension

Change the key cardinality and record count, then explain how the memory curve changes. Feed input from a generator to demonstrate that neither parser requires a materialized input list. Investigate whether parsing, rather than aggregation, dominates after the allocation optimization.
