# Processes, IPC, and the GIL

## Prerequisites

- Threading and synchronization

## Outcomes

- Explain process isolation, pickling boundaries, and start-method trade-offs.
- Execute a CPU-bound pure function in a process pool with explicit context.
- Distinguish GIL-enabled defaults from free-threaded builds and C-extension behavior.

## Mastery gate

Move a CPU-bound pipeline to processes, including input validation, worker importability, result ordering, exception propagation, and a measurement showing whether IPC overhead is justified.
