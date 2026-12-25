# Optional interview track

These exercises test whether what you learned survives time pressure, unfamiliar problems and changing requirements. They are optional, and do not replace the units or the releases of `streamforge`.

| Category | Exercises | What is tested | Start after |
|---|---|---|---|
| [Retrieval](retrieval/prompts.md) | R1–R5 | Predicting and explaining without looking anything up | the unit linked by each prompt |
| [Design review](design-review/exercises.md) | DR1–DR3 | Comparing designs for a given workload and its failures | stages 1 to 4, as linked |
| [Company-inspired](company-inspired/exercises.md) | CI1–CI4 | Transfer to larger scenarios with constraints | the releases and gates listed there |

The former debugging exercises are now runnable code with a contract. They are the *diagnose* tasks of five units:

| Task | Unit |
|---|---|
| a retry that changes the original message | [names-and-calls](../course/1-semantics/names-and-calls/) |
| a file that stays open, and portions that change | [iteration](../course/1-semantics/iteration/) |
| a report that takes longer every month | [equality-and-hashing](../course/1-semantics/equality-and-hashing/) |
| a decorator that loses its types | [typing](../course/3-engineering/typing/) |
| results in the wrong order, and lookups that never end | [asyncio-lifetimes](../course/4-concurrency/asyncio-lifetimes/) |

CI1 to CI4 have [prototypes](scenarios/) that you can run: `uv run python tools/learn.py practice` lists them. CI2 and CI3 continue where the gates of [threads-and-races](../course/4-concurrency/threads-and-races/) and [cancellation-under-load](../course/4-concurrency/cancellation-under-load/) end, with harder constraints.

Answers to the retrieval prompts are in [answers.md](retrieval/answers.md). `solutions/interview/` has reference reviews for all design reviews and scenarios: two acceptable designs with their costs, and a tempting one with its flaw. Keep both closed until you have written down your own.

## How to work

1. **State the contract.** Inputs, outputs, ownership, order, and what happens on failure.
2. **Try it without help.** Write predictions before you run code. For a design, state the workload and at least one alternative that you reject.
3. **Collect the evidence that the exercise asks for.** Its rubric counts, not the right keyword. Statements about speed need measurements, and statements about resources need a test.
4. **Compare, then change a condition.** Make the input one-shot, cancel during a blocked write, or make a key unhashable, and do it again. This follows the [rules for gates](../docs/assessment-rubrics.md#rules-for-gates).

## Connections to the package

- After [streamforge 1.0](../system/1.0/brief.md): R3, DR1 and CI1.
- After [streamforge 1.1](../system/1.1/brief.md): R5, DR2 and CI3.
- For the typed public interface of either: R4, DR3 and CI4.
