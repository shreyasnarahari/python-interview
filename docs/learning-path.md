# Learning path

The course is cumulative: each stage uses the ones before it.

## Where to begin

`uv run python tools/learn.py diagnose <stage>` asks 8 to 12 questions about a stage and gives you a short repair. It names the first unit in which something was missing. If nothing was, go on to the next stage. The stages are `1-semantics`, `2-object-model`, `3-engineering` and `4-concurrency`.

If you would rather see everything, begin with the first unit.

## How to work through a unit

1. **Predict.** `uv run python tools/learn.py predict <unit>` shows short programs and asks what they print. Do this before you read the lesson, because a wrong prediction tells you what to look for.
2. **Read** the unit's `lesson.md`.
3. **Build and diagnose.** Edit your copies in `work/`, then run `uv run python tools/learn.py check <unit>`.
4. **Pass the gate.** `uv run python tools/learn.py gate <unit>` opens once the first three steps are done.

`uv run python tools/learn.py status` shows how far you are.

## Stage 1: semantics

What names, values and calls really do.

1. [Names and calls](../course/1-semantics/names-and-calls/lesson.md) — `course/1-semantics/names-and-calls`
2. [Equality and hashing](../course/1-semantics/equality-and-hashing/lesson.md) — `course/1-semantics/equality-and-hashing`
3. [Iteration](../course/1-semantics/iteration/lesson.md) — `course/1-semantics/iteration`
4. [Errors and resources](../course/1-semantics/errors-and-resources/lesson.md) — `course/1-semantics/errors-and-resources`

## Stage 2: the object model

What `obj.name`, `a + b` and `class` do, and how to change it responsibly.

1. [Attribute lookup](../course/2-object-model/attribute-lookup/lesson.md) — `course/2-object-model/attribute-lookup`
2. [Descriptors](../course/2-object-model/descriptors/lesson.md) — `course/2-object-model/descriptors`
3. [Operators and containers](../course/2-object-model/operators-and-containers/lesson.md) — `course/2-object-model/operators-and-containers`
4. [Class creation](../course/2-object-model/class-creation/lesson.md) — `course/2-object-model/class-creation`

## Stage 3: engineering

Tests that find bugs, types that prevent them, packages that install, and logs that explain.

1. [Testing and debugging](../course/3-engineering/testing-and-debugging/lesson.md) — `course/3-engineering/testing-and-debugging`
2. [Typing](../course/3-engineering/typing/lesson.md) — `course/3-engineering/typing`
3. [Packaging](../course/3-engineering/packaging/lesson.md) — `course/3-engineering/packaging`
4. [Observability](../course/3-engineering/observability/lesson.md) — `course/3-engineering/observability`

**Then:** ship [streamforge 1.0](../system/1.0/brief.md), the first release of a package that you will keep changing. [How this works](../system/README.md).

## Stage 4: concurrency

Correct behavior when several things happen at once, fail, or are cancelled.

1. [Threads and races](../course/4-concurrency/threads-and-races/lesson.md) — `course/4-concurrency/threads-and-races`
2. [Processes](../course/4-concurrency/processes/lesson.md) — `course/4-concurrency/processes`
3. [Asyncio lifetimes](../course/4-concurrency/asyncio-lifetimes/lesson.md) — `course/4-concurrency/asyncio-lifetimes`
4. [Cancellation under load](../course/4-concurrency/cancellation-under-load/lesson.md) — `course/4-concurrency/cancellation-under-load`
5. [Free-threading](../course/4-concurrency/free-threading/lesson.md) — `course/4-concurrency/free-threading`

**Then:** ship [streamforge 1.1](../system/1.1/brief.md).

## Stage 5: CPython and performance

How the interpreter does its work, and how to find out instead of guessing.

1. [Execution and source](../course/5-cpython/execution-and-source/lesson.md) — `course/5-cpython/execution-and-source`
2. [Memory and garbage collection](../course/5-cpython/memory-and-gc/lesson.md) — `course/5-cpython/memory-and-gc`
3. [Performance investigation](../course/5-cpython/performance-investigation/lesson.md) — `course/5-cpython/performance-investigation`
4. [Native boundaries](../course/5-cpython/native-boundaries/lesson.md) — `course/5-cpython/native-boundaries`
5. [Subinterpreters](../course/5-cpython/subinterpreters/lesson.md) — `course/5-cpython/subinterpreters`

**Then:** nothing to ship yet. Release 1.3 uses this stage, after plugins.

## Stage 6: systems

Extending and changing what other people depend on.

1. [Imports and plugins](../course/6-systems/imports-and-plugins/lesson.md) — `course/6-systems/imports-and-plugins`
2. [API evolution](../course/6-systems/api-evolution/lesson.md) — `course/6-systems/api-evolution`

**Then:** ship [1.2](../system/1.2/brief.md) after the first unit, and [1.3](../system/1.3/brief.md) and [2.0](../system/2.0/brief.md) after the second. Defend the result against the rubric in [assessment-rubrics.md](assessment-rubrics.md).

## At the end

1. **Practise.** `uv run python tools/learn.py practice` lists two tasks against the clock for each stage. Take them some weeks after the stage, when you have forgotten the details.
2. **Defend.** `uv run python tools/learn.py ship defence` begins the [final defence](../assessment/defence/brief.md): a change request against your own `streamforge` 2.0.

## Optional interview track

Use [`interview/`](../interview/README.md) after the units it links to. It does not replace the gates or the releases.
