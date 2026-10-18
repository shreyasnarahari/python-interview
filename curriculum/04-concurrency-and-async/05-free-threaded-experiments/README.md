# Free-threaded experiments

## Prerequisites

- Threading, processes, and GIL fundamentals

## Outcomes

- Detect the active CPython GIL configuration without assuming a default build.
- Separate historical GIL mental models from free-threaded experiments.
- Identify thread-safety obligations that remain regardless of bytecode parallelism.

## Mastery gate

Run the same synchronized and unsynchronized workload on GIL-enabled and free-threaded interpreters, record versions/build flags, and explain why the results do not generalize to every CPython extension or workload.
