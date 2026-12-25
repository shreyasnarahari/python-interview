# Performance investigation

After this unit you can find out what really makes a program slow, reject the explanations that only sound right, and write a report whose conclusion follows from its data.

You need [processes](../../4-concurrency/processes/), where you measured first, and [memory-and-gc](../memory-and-gc/). The method does not depend on the language. The tools belong to the standard library, unless something else is said. An ID in brackets marks a statement that CI tests on every version.

## The model

A performance investigation has five steps, and the order matters:

1. **Question.** What is too slow, for which input, and how fast would be fast enough? Without this you cannot know when to stop.
2. **Profile.** Where does the time go? A profiler looks at the running program and says how much of the time each function had.
3. **Hypothesis.** "If I change *this*, *that* gets faster, *because* …". It must be able to fail.
4. **Measurement.** Compare the program with and without the one change. Nothing else may differ.
5. **Decision.** Keep the change, or do not. "No change" is a result.

A profile limits what you can win. If a function has 5 % of the time, then making it infinitely fast saves 5 %. So a profile is the cheapest way to reject a hypothesis: look at the share before you write any code.

| Share of the function | Function twice as fast | Function takes no time at all |
|---|---|---|
| 5 % | the program needs 97.5 % | 95 % |
| 50 % | 75 % | 50 % |
| 90 % | 55 % | 10 % |

A profile and a benchmark answer different questions. The profile says *where*, and is inexact about *how much*, because observing costs time. The benchmark says *how much*, and nothing about where. You need both, and in this order.

## Where the model stops

**The observer is part of the picture.** `cProfile` notes every single call and return. That is exact for the number of calls, but it charges a fixed price for each. A program with many tiny functions looks as if these functions were the problem. A **sampling** profiler looks at the program from outside, for example 1,000 times per second, and counts what it sees. It hardly disturbs, but it may miss what is rare, and it does not know how often something was called. From 3.15 on, `profiling.sampling` does this [claim:stdlib.profiling.package]. For older versions there are `py-spy` and others from the ecosystem.

| | `cProfile` | `profiling.sampling` (3.15) |
|---|---|---|
| Start a program | `python -m cProfile -s tottime app.py` | `python -m profiling.sampling run app.py` |
| Look at a running process | not possible | `python -m profiling.sampling attach PID` |
| See where a process hangs | not possible | `python -m profiling.sampling dump PID` |
| Keep the data, look later | `-o file`, then `pstats` | `run --binary -o file`, then `replay` |

The module `profile`, without the "c", is much slower than `cProfile`, and is deprecated since 3.15 [claim:stdlib.profile.deprecated].

**A number is a sample.** Run the same code twice, and you get two times. Other programs, the clock rate of the processor and the state of its caches all play a part. So one number says nothing. Take many, keep them all, and look at how far they lie apart. If the difference between two variants is smaller than that, you have not found a difference.

**The interpreter changes while you measure.** The first calls are slower, because modules get imported, caches are empty and instructions have not adapted yet. Run a few calls that do not count. If your build has a JIT compiler, say in the report whether it was on; by default it is off [claim:cpython.jit.off].

**A benchmark is a small world.** Ten users in the test data and ten thousand in reality can turn the result around. Use data that looks like the real data, in size and in shape.

## Worked examples

### Look at the share first

```python verified
import cProfile
import pstats


def parse(line: str) -> list[int]:
    return [int(part) for part in line.split(",")]


def is_new(values: list[int], seen: list[list[int]]) -> bool:
    return values not in seen


def load(lines: list[str]) -> int:
    seen: list[list[int]] = []
    for line in lines:
        values = parse(line)
        if is_new(values, seen):
            seen.append(values)
    return len(seen)


lines = [f"{number},{number + 1}" for number in range(1_500)]
profiler = cProfile.Profile()
assert profiler.runcall(load, lines) == 1_500
functions = pstats.Stats(profiler).get_stats_profile().func_profiles
share = {name: functions[name].cumtime / functions["load"].cumtime for name in ("parse", "is_new")}
assert share["is_new"] > share["parse"]  # about 0.9 and 0.06
```

`parse` looks expensive: it splits text and converts numbers. A reader who wants to be quick would begin there, and could gain a few percent at most. The profile points to one short line that searches a list. Here a set of tuples is the better structure, and the gain grows with the input.

`tottime` is the time inside a function, without the functions that it calls. `cumtime` includes them. Sort by `tottime` to find where the work is done, and by `cumtime` to find who asked for it.

### Fails: the pattern that was compiled only once anyway

A common piece of advice: compile a regular expression once, outside the loop. Here is a hypothesis that follows from it: "`re.sub` with a text compiles the pattern in each call. If that is so, the first call and the second one do the same work."

```python verified
import re
import sys

calls: list[str] = []


def note(frame: object, event: str, argument: object) -> None:
    if event == "call":
        calls.append(frame.f_code.co_name)


def functions_called() -> int:
    calls.clear()
    sys.setprofile(note)
    re.sub(r"[ \t]+x?", " ", "a  b")
    sys.setprofile(None)
    return len(calls)


first, second = functions_called(), functions_called()
assert first > 20
assert second < 5
```

The hypothesis is wrong. `re` keeps the patterns that it has compiled [claim:stdlib.re.keeps-patterns], so the second call only has to find it again. What remains is a small constant price for that. Is the advice useless, then? No: a compiled pattern with a name is easier to read, and in a very hot loop you may even measure a gain. But "it compiles every time" is not the reason, and if you expect a large gain, you will be disappointed.

Note how this was tested: by counting, without a clock. Whenever a hypothesis is about *how often* something happens, count it. A count is the same every time.

### How sure are you?

```python verified
import statistics

old = [21.3, 20.8, 25.1, 21.0, 20.9, 21.7, 20.7, 24.0, 21.1, 20.9]
new = [20.9, 20.9, 24.6, 20.6, 21.0, 21.0, 21.4, 23.1, 21.5, 20.4]

gain = 1 - statistics.median(new) / statistics.median(old)
rounds_won = sum(b < a for a, b in zip(old, new, strict=True))
assert 0 < gain < 0.01
assert rounds_won == 6
```

The new median is lower. But the new variant won 6 rounds of 10, which is what a coin does. The samples of a single variant lie 20 % apart. An honest conclusion is: no difference was found. It is *not*: both are equally fast. Perhaps there is a small one that these ten rounds cannot show.

Comparing round by round works because both variants ran in the same rounds. The two slow rounds, the third and the eighth, hit both. If you had measured `old` completely before `new`, a disturbance would have looked like a difference.

### The tool for small differences

`pyperf`, from the ecosystem, does what your build task does, and more. It starts many processes, because the layout of the memory and the hash values of strings differ between them. It repeats short calls until the clock is exact enough, and warns if the samples are unstable:

```bash
uv run --no-project --with pyperf python -m pyperf timeit -s "data = list(range(1000))" "sorted(data)"
```

Write your own runner to understand what can go wrong. Use `pyperf` when somebody will act on a difference of a few percent.

## Edge cases

- **Setup inside the timing.** Creating the input can take longer than the work. Prepare it before the clock starts, and freshly for every call: a function that sorts its input makes it easy for the next one.
- **Work that has not been done.** A generator returns at once. The time appears when somebody reads the values.
- **Results that differ.** A function that returns nothing is very fast. Compare all results, not only the first ones.
- **Checking inside the timing.** Comparing two long lists takes time as well. Stop the clock first.
- **The order.** What runs first warms the caches for what runs second. Change the order from round to round.
- **Memory** has its own instrument, `tracemalloc`, which slows the program down a lot. Never measure time and memory in the same run.
- **Several confirmed hypotheses.** Take the largest first, then profile again. The shares have changed, and the second one may be worth more or less than before.

## When not to use it

- **When it is fast enough.** Say what "enough" means, and stop there. Every optimization makes code harder to change.
- **When the algorithm is wrong.** You do not need twenty rounds to choose between a search through a list and a set for a million names.
- **As a test.** A test that demands "below 50 ms" fails on a busy machine and passes on a fast one. Test the *result*, or count the work, as the contracts of this course do.
- **To win an argument in general.** "Comprehensions are faster than loops" depends on the version, the body and the data. Measure the program that you have.

## Sources

- [Python profilers](https://docs.python.org/3/library/profile.html), [profiling](https://docs.python.org/3/library/profiling.html), [timeit](https://docs.python.org/3/library/timeit.html), [time.perf_counter](https://docs.python.org/3/library/time.html#time.perf_counter)
- [PEP 799: A dedicated profiling package](https://peps.python.org/pep-0799/)
- [pyperf](https://pyperf.readthedocs.io/), in particular "How to get reproducible benchmark results"
- [How to write a performance report](../../../docs/performance-reports.md) in this course
