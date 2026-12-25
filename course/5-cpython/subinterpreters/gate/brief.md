# Gate: which way for which work?

`starter/workloads.py` has four small pieces of work. They ask for different things. Measure all four ways of your build task on them, and write a decision record. Do not change `workloads.py`.

You need two builds of Python: a normal one, 3.14 or later, and a free-threaded one. `uv run --no-project --python 3.14t python ...` gets the second one for you.

## The data

For each measurement, save a file in the format of a [measurement](../../../../docs/performance-reports.md#a-measurement). The names of the samples are `serial`, `threads`, `processes` and `interpreters`. Every sample includes creating and closing the pool, because a program pays for that, too. Take at least ten rounds, with the ways interleaved: your runner from `performance-investigation` does that.

- On the normal build: all four workloads.
- On the free-threaded build: at least `compute`.

A new interpreter does not see changes that your program has made to `sys.path`. Start the program with `PYTHONPATH` set to the folder of `workloads.py`.

## The record

Write `decision.toml`:

```toml
[measurements]                 # the files, by workload
normal = { compute = "compute-normal.json", wait = "...", tiny = "...", large = "..." }
free_threaded = { compute = "compute-free-threaded.json" }

[wins]                         # on the normal build
serial = []                    # the workloads in which this way is the clear winner
threads = []
processes = []
interpreters = []

[speedup]                      # median of serial divided by median of threads, for "compute"
threads_normal = 0.0
threads_free_threaded = 0.0

[shared]                       # what happens if you send this to another interpreter
bytes = ""                     # "same memory", "copy" or "error"
list = ""
memoryview = ""
lock = ""
generator = ""
object = ""                    # an instance of a class of your own, in a module

[decision]
use = ""                       # one of the four ways
because = ""                   # at least 40 words
limits = []                    # at least two things that this way cannot do or that can go wrong
```

A way is the **clear winner** for a workload if its median is at least 5 % below that of every other way, and it was faster than each of them in at least 80 % of the rounds. It can happen that nobody is, or that a way never wins. Then say so: an empty list is a result.

The decision is about this service: *It runs on a normal build of Python 3.15. It answers 20 requests per minute. Each one needs half a second of pure Python work on a table of 200 MB, which is only read. The table changes once per hour.* There is more than one good answer. Yours has to fit your data.

Afterwards, answer for yourself: what would you have to measure in addition if there were 200 requests per second instead?
