# Modern Python mastery learning path

The core path is cumulative. Complete each module lab and its mastery gate before relying on the corresponding skill in a project. Experienced developers may take a stage diagnostic and enter at the first stage containing an unfamiliar competency.

## Stage 1 — Language semantics

Build reliable mental models before implementation details.

1. [Names, objects, and mutability](../curriculum/01-language-semantics/01-names-objects-mutability/README.md) — `curriculum/01-language-semantics/01-names-objects-mutability`
2. [Control flow and pattern matching](../curriculum/01-language-semantics/02-control-flow-pattern-matching/README.md) — `curriculum/01-language-semantics/02-control-flow-pattern-matching`
3. [Functions, scope, and annotations](../curriculum/01-language-semantics/03-functions-scope-annotations/README.md) — `curriculum/01-language-semantics/03-functions-scope-annotations`
4. [Data structures, equality, and hashing](../curriculum/01-language-semantics/04-data-structures-equality-hashing/README.md) — `curriculum/01-language-semantics/04-data-structures-equality-hashing`

## Stage 2 — Pythonic design

Use protocols and composition to build clear, resource-safe APIs.

1. [Iterators, generators, and streaming](../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md) — `curriculum/02-pythonic-design/01-iterators-generators-streaming`
2. [Exceptions and context managers](../curriculum/02-pythonic-design/02-exceptions-context-managers/README.md) — `curriculum/02-pythonic-design/02-exceptions-context-managers`
3. [Data model, OOP, and descriptors](../curriculum/02-pythonic-design/03-data-model-oop-descriptors/README.md) — `curriculum/02-pythonic-design/03-data-model-oop-descriptors`
4. [Protocols, generics, and dataclasses](../curriculum/02-pythonic-design/04-protocols-generics-dataclasses/README.md) — `curriculum/02-pythonic-design/04-protocols-generics-dataclasses`
5. [Standard library by problem](../curriculum/02-pythonic-design/05-standard-library-by-problem/README.md) — `curriculum/02-pythonic-design/05-standard-library-by-problem`

**Integration evidence:** complete `projects/01-streaming-cli` after the engineering stage.

## Stage 3 — Engineering

Make correctness, diagnostics, and distribution part of everyday coding.

1. [Testing and debugging](../curriculum/03-engineering/01-testing-debugging/README.md) — `curriculum/03-engineering/01-testing-debugging`
2. [Logging and observability](../curriculum/03-engineering/02-logging-observability/README.md) — `curriculum/03-engineering/02-logging-observability`
3. [Advanced static typing](../curriculum/03-engineering/03-advanced-static-typing/README.md) — `curriculum/03-engineering/03-advanced-static-typing`
4. [Packaging, dependencies, and CI](../curriculum/03-engineering/04-packaging-dependencies-ci/README.md) — `curriculum/03-engineering/04-packaging-dependencies-ci`

## Stage 4 — Concurrency and async

Prove lifetime and synchronization behavior under failure.

1. [Threading and synchronization](../curriculum/04-concurrency-and-async/01-threading-and-synchronization/README.md) — `curriculum/04-concurrency-and-async/01-threading-and-synchronization`
2. [Processes, IPC, and the GIL](../curriculum/04-concurrency-and-async/02-processes-ipc-and-gil/README.md) — `curriculum/04-concurrency-and-async/02-processes-ipc-and-gil`
3. [Asyncio task lifetimes](../curriculum/04-concurrency-and-async/03-asyncio-task-lifetimes/README.md) — `curriculum/04-concurrency-and-async/03-asyncio-task-lifetimes`
4. [Cancellation, backpressure, and context](../curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/README.md) — `curriculum/04-concurrency-and-async/04-cancellation-backpressure-context`
5. [Free-threaded experiments](../curriculum/04-concurrency-and-async/05-free-threaded-experiments/README.md) — `curriculum/04-concurrency-and-async/05-free-threaded-experiments`

**Integration evidence:** complete `projects/02-resilient-async-pipeline`.

## Stage 5 — CPython and performance

Connect observable behavior to versioned implementation details and measurements.

1. [Bytecode and frames](../curriculum/05-cpython-and-performance/01-bytecode-and-frames/README.md) — `curriculum/05-cpython-and-performance/01-bytecode-and-frames`
2. [Reference counting and cyclic GC](../curriculum/05-cpython-and-performance/02-reference-counting-and-cyclic-gc/README.md) — `curriculum/05-cpython-and-performance/02-reference-counting-and-cyclic-gc`
3. [Memory and the buffer protocol](../curriculum/05-cpython-and-performance/03-memory-and-buffer-protocol/README.md) — `curriculum/05-cpython-and-performance/03-memory-and-buffer-protocol`
4. [Profiling and benchmarking](../curriculum/05-cpython-and-performance/04-profiling-and-benchmarking/README.md) — `curriculum/05-cpython-and-performance/04-profiling-and-benchmarking`
5. [Native optimization options](../curriculum/05-cpython-and-performance/05-native-optimization-options/README.md) — `curriculum/05-cpython-and-performance/05-native-optimization-options`

**Integration evidence:** complete `projects/03-performance-investigation`.

## Stage 6 — Expert synthesis

Build and maintain extensible systems without unnecessary magic.

1. [Import system and plugins](../curriculum/06-expert-synthesis/01-import-system-and-plugins/README.md) — `curriculum/06-expert-synthesis/01-import-system-and-plugins`
2. [Metaprogramming trade-offs](../curriculum/06-expert-synthesis/02-metaprogramming-tradeoffs/README.md) — `curriculum/06-expert-synthesis/02-metaprogramming-tradeoffs`
3. [Context variables and diagnostics](../curriculum/06-expert-synthesis/03-contextvars-and-diagnostics/README.md) — `curriculum/06-expert-synthesis/03-contextvars-and-diagnostics`
4. [Compatibility and migration](../curriculum/06-expert-synthesis/04-compatibility-and-migration/README.md) — `curriculum/06-expert-synthesis/04-compatibility-and-migration`

**Final evidence:** complete `projects/04-capstone-plugin-package` and defend its design against the capstone rubric.

## Optional interview track

Use `interview/` only after the related mastery gate. It provides retrieval, debugging, design-review, and company-inspired practice; it is not a substitute for the projects.
