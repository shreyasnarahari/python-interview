# resilient-pipeline

`resilient-pipeline` 1.0.0 is the reference distribution for Project 2. Its `resilient_pipeline` package provides a bounded asynchronous ingestion pipeline with explicit task ownership, transient retries, timeouts, ordered results, and contextual diagnostics.

The package has no runtime dependencies outside the standard library and requires Python 3.12 or newer. Transport implementations are supplied by the caller; the reference tests use a deterministic fake rather than a network service.

The repository-level project README defines the learning contract, failure semantics, tests, and mastery extension.
