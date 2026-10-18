# Threading and synchronization

**Category: Python semantics with CPython-specific scheduling.** A read-modify-write operation is a compound state transition. The GIL on a default CPython build does not make a sequence of Python operations atomic.

A deterministic race test controls the interleaving: both workers read the same value, wait at a `Barrier`, and then write. This is stronger than starting many threads and hoping a lost update occurs.

Locks protect invariants, not merely individual variables. Keep critical sections small, but large enough to cover the complete compound transition. Return snapshots under the same lock when reading mutable state.

Deadlocks require more than “use locks.” Establish a global lock order, use timeouts where appropriate, and avoid calling arbitrary external code while holding a lock. `RLock` addresses reacquisition by one thread; it does not fix inconsistent ordering between threads.

Threads are useful for many I/O-bound waits because blocking libraries often release the CPython GIL. Verify that the specific library and workload behave that way instead of treating “threads for I/O” as a universal performance law.
