# Curriculum authoring guide

A module teaches an observable capability, not a collection of trivia.

## Required module contract

Each module contains `README.md`, `lesson.md`, `references.md`, an executable `experiments/` example, a learner `lab/`, and a tested `solution/`.

The README has these sections:

1. `Prerequisites`: modules or skills needed first.
2. `Outcomes`: actions the learner can perform afterward.
3. `Mastery gate`: an unseen or substantially different task used to demonstrate competence.

The lab states contracts and edge cases. Its starter is intentionally incomplete and its tests use the `exercise` marker. Reference solutions contain no exercise marker and run in the default test suite.

## Executable documentation

Use `python verified` only for self-contained blocks that CI can execute. Use `python illustrative` for fragments, pseudo-code, or examples requiring surrounding application code. An unclassified Python fence is a validation error.

Do not paste expected disassembly, allocation sizes, timing, or identity results without naming the interpreter and context. Prefer language-level assertions over accidents of one interactive session.

## Reference-solution quality

Reference code uses modern annotations, explicit resource ownership, useful error behavior, and tests for boundary conditions. Solutions explain alternatives and trade-offs rather than presenting one implementation as universally correct.
