# Competency map

| Stage | Learner can | Required evidence |
|---|---|---|
| Language semantics | Predict name binding, mutation, equality, hashing, control flow, and function-scope behavior without relying on implementation accidents. | Boundary-focused labs plus an unseen object-model and API-semantics task. |
| Pythonic design | Build lazy, resource-safe, composable APIs using iteration, exceptions, context managers, data-model protocols, and generic interfaces. | Streaming and descriptor labs; design rationale comparing simpler alternatives. |
| Engineering | Specify typed contracts, test behavior and invariants, diagnose failures, emit useful logs, and build installable distributions. | Project 1 passes runtime tests, strict typing, lint, build, and isolated installation. |
| Concurrency and async | Reproduce races, coordinate threads, choose processes or threads from workload evidence, and enforce async cancellation and backpressure. | Deterministic concurrency labs and Project 2 failure-injection tests. |
| CPython and performance | Distinguish language guarantees from versioned CPython behavior; profile before optimizing and interpret measurements critically. | Project 3 baseline, hypothesis, benchmark data, memory analysis, and accept/reject decision. |
| Expert synthesis | Design plugin and descriptor mechanisms, propagate execution context, migrate legacy APIs, and choose the least powerful sufficient abstraction. | Project 4 design defense and unseen maintenance assessment. |

## Cross-cutting competencies

These are not one-off modules:

- **Annotations and runtime tests** begin in Stage 1 and become stricter in every later stage.
- **Primary-source reading** begins with language documentation and progresses to PEPs and selected CPython source.
- **Debugging** uses failing labs rather than only correct demonstrations.
- **Design communication** requires every project to explain rejected alternatives and operational trade-offs.
- **Version awareness** is mandatory for bytecode, GC, allocators, identity, GIL, and free-threaded material.

## Interview competency mapping

Interview retrieval tests recall; debugging prompts test diagnosis; design-review prompts test trade-offs; company-inspired scenarios test transfer. None of these substitutes for the project evidence above.
