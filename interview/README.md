# Optional mastery-based interview track

Use this track to test whether curriculum skills survive time pressure, unfamiliar symptoms, and changing constraints. It contains **17 original exercises**: five retrieval, five debugging, three design review, and four company-inspired scenarios. It replaces question-bank memorization with observable evidence.

This track is optional and cumulative. Attempt an exercise only after passing the mastery gate in each linked curriculum module. **Interview answers do not replace module labs, mastery gates, or building the projects.** A polished explanation without working project evidence is not mastery.

## Tracks and prerequisites

| Category | Exercises | What is tested | Start after |
|---|---:|---|---|
| [Retrieval](retrieval/prompts.md) | R1–R5 | Closed-book prediction and precise explanation | The module linked by each prompt |
| [Debugging](debugging/exercises.md) | D1–D5 | Reproduction, root cause, minimal repair, and regression evidence | Stages 1–5 as tagged |
| [Design review](design-review/exercises.md) | DR1–DR3 | Comparing designs under explicit workloads and failures | Stages 2–4 as tagged |
| [Company-inspired](company-inspired/exercises.md) | CI1–CI4 | Transfer to original, constrained system scenarios | Projects and gates listed by each scenario |

Retrieval answers are in [answers.md](retrieval/answers.md); debugging diagnoses and reference repairs are in [diagnoses.md](debugging/diagnoses.md). Keep them closed until you have produced the required evidence.

## Evidence-first workflow

1. **Set the contract.** Restate inputs, outputs, ownership, ordering, and failure behavior. Identify the relevant module mastery gate.
2. **Attempt unaided.** For retrieval, write predictions before running code. For debugging, reproduce with a deterministic boundary case before editing. For design and scenarios, state the workload and at least one rejected alternative.
3. **Collect the exercise's evidence.** Use its rubric rather than awarding credit for recognizing a term. Timing claims need measurements; resource claims need cleanup or boundedness tests.
4. **Compare, then transfer.** After reading a reference answer, change a constraint—for example, make input one-shot, cancel during a blocked write, or make a key unhashable—and repeat. This follows the [mastery-gate rules](../docs/assessment-rubrics.md#mastery-gate-rules).
5. **Return to the projects.** Promote a useful repair or design into project code only with tests, typing, and documentation. Do not treat an interview sketch as production-ready.

## Project connections

- After [Project 1: bounded-memory streaming CLI](../projects/01-streaming-cli/README.md), use R3, D2, D5, DR1, and CI1 to revisit lazy consumption, resource ownership, and memory claims. Project 1 remains the integration evidence for parsing and aggregation.
- After [Project 2: resilient async ingestion pipeline](../projects/02-resilient-async-pipeline/README.md), use R5, D3, DR2, and CI3 to probe cancellation, bounded concurrency, and failure propagation. Project 2 remains the integration evidence for a working pipeline.
- Use D4, DR3, and CI4 to strengthen the typed public contracts in either project. A cast or annotation is not runtime validation.

The broader evidence standard is in the [competency map](../docs/competency-map.md) and [assessment rubrics](../docs/assessment-rubrics.md). For implementation behavior tied to CPython, name the interpreter and version; Python 3.12+ language features here do not make implementation accidents into language guarantees.
