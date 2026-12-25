# Competency map

Each row names what you can do after a stage, and where that is checked.

| Stage | You can | Checked by |
|---|---|---|
| 1 Semantics | say which objects exist, who shares them, what counts as equal, when an iterator reads and closes, and where an error is handled | the contracts and gates of 4 units |
| 2 Object model | predict `obj.name` and `a + b`, write descriptors and container types, and choose the weakest tool that changes a class | the contracts and gates of 4 units; lookups are compared with the interpreter |
| 3 Engineering | write tests that find bugs, types that reject wrong calls, packages that install, and logs that explain an incident | the contracts and gates of 4 units; wheels are built, installed and tested in empty environments. Then streamforge 1.0 |
| 4 Concurrency | force a race, avoid a deadlock, split work over processes, own every task, and stay correct under cancellation and load, with and without a GIL | the contracts and gates of 5 units; interleavings and cancellation points are forced, not awaited. Then streamforge 1.1 |
| 5 CPython and performance | answer a question with the source of a release, say what keeps an object alive, defend a performance decision with data, and decide about native code and about threads, processes or interpreters | the contracts and gates of 5 units: quoted source lines are checked, a report is rejected if its conclusion does not follow from its raw data, and every allocation of C code is made to fail once |
| 6 Systems | extend imports, cut the start-up time of a command, and evolve a public interface without breaking its users | the contracts and gates of 2 units: each breaking change is proven by a client that fails because of it alone. Then streamforge 1.2, 1.3 and 2.0: old clients are run against every new wheel |

## Across all stages

- **Versions.** Every statement that depends on the Python version or on CPython cites a claim with a probe. `tools/check_claims.py` tests all claims on 3.12, 3.13, 3.14, 3.15 and the free-threaded builds of 3.14 and 3.15.
- **Diagnosis.** Every unit but `subinterpreters` has broken code with a symptom, not only tasks to build something.
- **Judgment.** Every lesson says when not to use its technique. Performance reports need rejected hypotheses.
- **Transfer.** Two tasks against the clock for each stage show whether you can repair code that you have never seen. `learn.py practice` runs them.
- **Evolution.** The final defence is a change request against your own package. Code checks that old clients, old plugins and old files go on working; a reviewer asks for the reasons.

The optional interview track tests recall, comparing designs, and transfer. It does not replace the evidence above.
