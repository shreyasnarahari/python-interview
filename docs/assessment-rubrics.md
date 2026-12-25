# Assessment rubrics

## What code checks

For every unit, `tools/learn.py` checks four things:

1. **Prediction:** you have said what short programs print, before you saw it. Wrong answers count as done, because they show you what to read. `status` shows how many were right at the last attempt.
2. **Build:** your code fulfills the contract. The contract also rejects a list of known mistakes, so passing it means something.
3. **Diagnose:** you have found and repaired the cause of a symptom, and what worked before still works.
4. **Gate:** you have solved a new problem with the same ideas. The gate opens only after the first three.

The references are in the same repository, and nothing stops you from reading them. A passed gate proves something only if you did not.

## What no code can check

Ask yourself, or a colleague, after each unit:

- **Explanation:** can you explain the behavior in terms of the language, and say which part is a detail of CPython?
- **Transfer:** can you solve a variant without looking at your first solution?
- **Judgment:** can you name a case in which you would *not* use this technique?
- **Craft:** is the code typed, tested, safe with resources, and as simple as the problem allows?

The questions at the end of each gate brief belong here, too.

## Project rubric

Use it for `streamforge` in [`system/`](../system/README.md). Score each dimension as `not demonstrated`, `partial`, or `demonstrated`. The package passes only when every dimension is demonstrated.

- **Interface and invariants:** public contracts are explicit, and misuse fails in a predictable way.
- **Correctness under failure:** exceptions, cancellation, cleanup and partial completion are tested.
- **Resources:** memory, files, tasks, threads and processes have clear owners and limits.
- **Types and maintainability:** strict analysis passes, and public types express the design without unnecessary `Any`.
- **Verification:** tests cover behavior and invariants, and statements about performance come with evidence that can be reproduced.
- **Observability:** logs identify the operation and its context without leaking data.
- **Packaging:** the package builds and installs in isolation, and test tools are not dependencies.
- **Evolution:** clients of every earlier release still work, and what breaks was announced and explained.
- **Judgment:** alternatives and rejected approaches are documented with concrete reasons.

## The final defence

[`assessment/defence/`](../assessment/defence/brief.md) is a change request against version 2.0 of your package. The contract tests what code can check. You answer the rubric above in writing, and somebody else goes through it with you, with the help of the [review guide](../assessment/defence/review-guide.md).

## Rules for gates

Do not read the reference before you have tried. After comparing your solution with it, change the requirements or the kind of input and do the task again. Repeating a solution from memory is not transfer.
