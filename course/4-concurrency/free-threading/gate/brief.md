# Gate: audit a module for threads

`metrics.py` next to this brief was written for one thread. It will be used by many, on builds with and without a GIL. Do not change it. Say what is wrong with it, and prove it.

**1. The audit.** Fill in `AUDIT` in your copy of the starter: one `Finding` for each of the six public methods. `needs_lock` says whether the method can break an invariant when other threads use the same object. `reason` explains why in at least 40 characters. For a method that is fine as it is, explain what makes it fine.

**2. The proof.** For each method that needs a lock, add a function to `PROOFS`. It receives a `Lab` and must

- raise `AssertionError` or another error with the class as it is, every time you run it;
- pass if every method of the class holds one common lock.

`lab.new()` creates a `Metrics` object. `lab.interleave(action, other)` runs `action()` and calls `other()` in a second thread before *every* line of `metrics.py` that `action` runs, including the first one. It returns the results of all calls of `other()`. If an object is locked, `other()` has to wait until `action()` lets go.

A proof has to show the wrong *result*, not merely that two threads were there. "Before every line" is more than you may want: for some methods, `other()` should do different things on different calls.

A method that is safe on its own can still be part of a problem in another one. List the method in which the invariant breaks, and use the other one in its proof.

Afterwards, answer for yourself: which of your findings would a stress test on a normal build have found? And if you add the locks, which of the methods could you then combine safely, and which not?
