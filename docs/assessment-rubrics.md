# Assessment rubrics

## Module mastery

A module is mastered only when all four criteria are met:

1. **Correctness**: the implementation satisfies normal, boundary, and failure contracts without depending on test-specific details.
2. **Explanation**: the learner predicts behavior and explains it using language semantics or an explicitly identified implementation detail.
3. **Transfer**: the learner solves a new variant rather than reproducing the worked solution.
4. **Engineering**: the code is annotated, tested, resource-safe, and uses the simplest suitable abstraction.

## Project rubric

Score each dimension as `not demonstrated`, `partial`, or `demonstrated`. A capstone passes only when every dimension is demonstrated.

- **API and invariants**: public contracts are explicit and misuse fails predictably.
- **Correctness under failure**: exceptions, cancellation, cleanup, and partial completion are tested.
- **Resource behavior**: memory, file handles, tasks, threads, and processes have clear ownership and bounds.
- **Typing and maintainability**: strict analysis passes; public types express the design without unnecessary `Any`.
- **Verification**: tests cover behavior and invariants; performance claims include reproducible evidence.
- **Observability**: logs and diagnostics identify operation and context without leaking payloads.
- **Packaging**: the project builds and installs in isolation; runtime and development dependencies are separated.
- **Design judgment**: alternatives and rejected approaches are documented with concrete reasons.

## Mastery-gate rules

Do not copy the reference solution before attempting the lab. After comparing solutions, change the requirements or input model and repeat the task. A memorized implementation does not satisfy the transfer criterion.
