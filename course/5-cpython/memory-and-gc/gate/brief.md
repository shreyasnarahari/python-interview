# Gate: a process that grows

`service.py` next to this brief grows while it runs. Most of its requests are harmless. At least four things in it look as if they could be the reason, and most of them are not. Find the cause with data, repair it, and show that it is gone. Do not change `service.py`.

**1. A tool.** Write `growing_lines(run, rounds=5)`. It calls `run()` again and again, and finds the lines of code whose memory grows every time.

- It first calls `run()` twice without measuring. What a program sets up once is no leak.
- Then it calls `run()` `rounds` more times, and looks at the memory of each line before the first and after every one of them. Garbage that the collector would free must not count.
- It returns a dictionary from `"file.py:12"` (name of the file without its folder, and line) to the bytes that this line has gained per round on average. It contains only lines that have grown in *every* round, with the largest first.
- The memory that measuring itself needs does not appear. For a program that does not grow, the result is empty.
- `tracemalloc` runs afterwards only if it did before.

**2. The repair.** Your file has its own `Service`, a repaired copy of the one in `service.py`. Copy whatever it needs. Everything that it did right must stay as it is, `set_language()` included. When `handle()` has ended, in whatever way, nothing of the document may be left.

**3. The report.** Fill in `REPORT`:

- `allocated_at`: a line that grows, as your tool names it for `service.py`.
- `kept_by`: what refers to the documents that should be gone, as `"Class.attribute"`. This is not the same question. `tracemalloc` knows where memory came from, not who holds it. `gc.get_objects()` and `gc.get_referrers()` do.
- `environment`: the Python version, the build and the platform of your measurement, and its date.
- `before` and `after`: the bytes in use after each of at least five equal rounds, for the original and for your repaired service. Raw numbers, as measured.
- `rejected`: at least two other suspects in `service.py`, each with a sentence that says why it does not grow without limit. The keys have the form `"Class.attribute"` or `"function"`.

Afterwards, answer for yourself: how would you have found this in a process that is already running, and that you must not stop?
