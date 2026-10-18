# Project 1 — Bounded-memory streaming CLI

Build `streamlog`, an installable command-line tool that summarizes newline-delimited JSON events.

## Contract

Each nonblank line contains an object with a `level` (`DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`) and a string `message`. Parse input lazily, report total and per-level counts in fixed level order, and never include raw messages in errors or logs.

Invalid JSON, missing fields, wrong field types, and unknown levels must identify the 1-based line number and preserve the original exception as a cause where applicable. The five-level counts mapping keeps aggregation memory bounded; input size must not drive retained event storage.

## Evidence

- Reference package: `solution/src/streamlog/`
- Behavioral, lazy-consumption, failure, and property tests: `solution/tests/`
- Incomplete learner model: `starter/streamlog_starter.py`
- Automated wheel/sdist build and isolated installation: `tools/check_packaging.py`

Run reference tests with `uv run pytest projects/01-streaming-cli/solution/tests`. Run the learner task with `uv run pytest -m exercise projects/01-streaming-cli/starter`.

## Mastery extension

Add an output path and atomic report replacement, then demonstrate with a large generated stream that only the current line and fixed counts are retained. Document how you measured that claim.
