# Gate: where do processes start to win?

Sending a task to another process costs something, and that cost does not depend on how much work the task contains. So there is a *task size* below which processes are slower than a plain loop. Find it for the workload in the starter, on your machine, and show the data behind your answer.

There is no required speed. An answer such as "never, up to this size" is fine if your samples say so.

**Part 1: the tool.** Complete `measure()` and `crossover()`. Their docstrings state what must hold.

**Part 2: the report.** Run `uv run python work/4-concurrency/processes/gate.py`. It prints a `REPORT`. Paste it over the empty one in the file, then write the conclusion yourself. The contract checks that

1. the environment is filled in: Python version, platform, number of CPUs, workers and start method;
2. there are at least 5 task sizes with at least 5 raw samples per variant;
3. processes lose at the smallest size, because otherwise you have not seen the lower side of the crossover;
4. `crossover` equals what your own function computes from the samples;
5. `conclusion` is at least 80 characters long and contains the crossover, or the largest size you measured if there is none.

Before you run it, write down a guess. One round trip to a worker takes a few hundred microseconds. One call of `work()` takes well under one. What does that suggest?

Afterwards, answer for yourself: which numbers would change on a machine with twice as many CPUs, with `spawn` instead of your start method, or with a task that returns a large list?
