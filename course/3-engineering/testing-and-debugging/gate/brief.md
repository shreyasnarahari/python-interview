# Gate: let the computer find the bug

`lru.py` next to this brief contains a small cache. It has one bug, in a case that few people would think of testing. Do not search for it by reading. Write a machine that finds it, and that would find the next one, too.

**What the cache promises**

- `LruCache(capacity)` keeps at most `capacity` entries.
- `put(key, value)` stores a value. If the key is new and the cache is full, the entry that was used longest ago is removed first.
- `get(key, default=None)` returns the value, or `default` for a missing key. `None` is a value like any other.
- Both `put` and a successful `get` count as using the key. Asking for a missing key changes nothing.
- `delete(key)` removes an entry and returns `True`, or returns `False` if there was none.
- `len(cache)` is the number of entries, and `keys()` lists the keys from the one that was used longest ago to the latest.

**1. The machine.** Write `make_machine(cache_class)` in your copy of the starter. It returns a subclass of Hypothesis's `RuleBasedStateMachine` that uses a cache of this class at random, next to a simple *model* that you are sure of, and compares the two. The model may be slow, but it must be obviously right.

The contract runs your machine against a correct cache, where it must find nothing, and against seven caches with different bugs, where it must find something each time. It uses 200 runs of up to 30 steps.

**2. The bug.** Let your machine run against `lru.py`. Hypothesis shrinks a failure to a short example. Write it down as `COUNTEREXAMPLE`: the capacity, and a list of steps such as `("put", "a", 1)`, `("get", "a")`, `("delete", "a")` and `("keys",)`. After these steps, the last one must return something else than a correct cache would. At most 5 steps are allowed.

**3. The cause.** Explain in `CAUSE`, in at least 60 characters, what the code does wrong.

Afterwards, answer for yourself: which bug could a cache have that your machine can never find, however long it runs?
