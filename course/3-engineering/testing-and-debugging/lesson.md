# Testing and debugging

After this unit you can write tests that notice mistakes, tell a test that proves something from one that only runs, and find a bug by narrowing down instead of guessing.

Statements about `pytest`, Hypothesis and `mock` describe these tools (ecosystem and library). An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

**A test is an experiment that can fail.** It is worth as much as the number of mistakes it would notice. Coverage does not measure that: it counts the lines that ran, not the results that somebody looked at.

So ask of every test: *which wrong version of the code would make it red?* If you cannot name one, the test proves nothing. You can also try it out. Break the code on purpose and see whether the tests complain. This idea is called *mutation testing*, and the contracts of this course are built on it.

Good tests come from the specification, not from the code. Go through it sentence by sentence. For each rule, look for an example that breaks *only this rule*. If a text is wrong in two ways, a program that forgets one of the checks still rejects it because of the other, and you learn nothing.

**Debugging is the same game backwards.** You have a failure and look for the experiment that explains it. Make it repeatable, make it small, and change one thing at a time.

## Where the model stops

**A test can only find what you thought of.** For everything else, describe a *property* that always holds, and let a tool look for a counterexample.

**Passing once does not mean passing always.** A test is flaky if its result depends on something that it does not control: time, random numbers, the order of a set, other tests, the network, or threads. Running it again makes the light green and leaves the cause in place. Find out what it depends on, and take control of that.

**A test that hangs says nothing at all**, unless you ask the process what it is waiting for.

## Worked examples

### Fails: three tests that cannot fail

```python verified
import warnings


def is_valid(name: str) -> bool:
    return True  # a bug: everything is valid


def check(name: str) -> None:
    pass  # another bug: it should raise ValueError for an empty name


def test_one() -> None:
    try:
        check("")
    except ValueError as error:
        assert "empty" in str(error)


def test_two() -> None:
    for name in [n for n in ("", " ") if not is_valid(n)]:
        assert not is_valid(name)


with warnings.catch_warnings():
    warnings.simplefilter("ignore")  # Python does warn about the next one
    exec('def test_three():\n    assert (is_valid("") is False, "an empty name is not valid")')

test_one()
test_two()
test_three()
```

All three pass, and the code is wrong in every way. The first test has its assertion in a branch that does not run. The second loops over an empty list. In the third, the parentheses make a tuple of two elements, and a tuple that is not empty is true.

`pytest.raises` repairs the first one, because it fails if nothing is raised. Name the exception that you expect. `pytest.raises(Exception)` is also happy with a `NameError` from a typo in the test itself.

**See each test fail once.** Write it before the code, or break the code for a moment. That takes ten seconds and would have caught all three.

### Properties instead of examples

An example says what happens for one input. A property says what holds for all of them. Hypothesis generates the inputs and, when it finds a failure, looks for the smallest one.

```python verified
from hypothesis import given, settings
from hypothesis import strategies as st


def encode(text: str) -> list[tuple[str, int]]:
    """Run-length encoding: "aab" becomes [("a", 2), ("b", 1)]."""
    result: list[tuple[str, int]] = []
    for char in text:
        if result and result[-1][0] == char:
            result[-1] = (char, result[-1][1] + 1)
        else:
            result.append((char, 1))
    return result


def decode(pairs: list[tuple[str, int]]) -> str:
    return "".join(char * count for char, count in pairs)


@settings(max_examples=200, database=None)
@given(st.text(alphabet="ab", max_size=20))
def test_round_trip(text: str) -> None:
    pairs = encode(text)
    assert decode(pairs) == text
    assert all(left[0] != right[0] for left, right in zip(pairs, pairs[1:]))


test_round_trip()
```

Useful properties are often of one of these kinds:

- **There and back:** decoding what was encoded gives the original.
- **Two ways, one result:** the fast version agrees with a slow one that is obviously right.
- **Something never changes:** sorting keeps all elements.
- **Always within limits:** the result is never negative.

Look at the alphabet in the example. With all of Unicode, two equal characters next to each other would be rare, and the interesting case would hardly ever come up. *Choose inputs so that the interesting cases are likely.*

### Sequences of operations

For something with a state, single calls are not enough. A **state machine** lets Hypothesis choose the sequence. You describe the operations as rules, and keep a simple model next to the real object:

```python verified
from hypothesis import HealthCheck, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule, run_state_machine_as_test


class Stack:
    """A stack with a maximum size. When it is full, the oldest element disappears."""

    def __init__(self) -> None:
        self.items: list[int] = []

    def push(self, item: int) -> None:
        self.items.append(item)
        if len(self.items) > 3:
            self.items.pop()  # a bug: this removes the newest element

    def pop(self) -> int | None:
        return self.items.pop() if self.items else None


class StackMachine(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.stack, self.model = Stack(), list[int]()

    @rule(item=st.integers(0, 9))
    def push(self, item: int) -> None:
        self.stack.push(item)
        self.model = [*self.model, item][-3:]

    @rule()
    def pop(self) -> None:
        assert self.stack.pop() == (self.model.pop() if self.model else None)


many = settings(database=None, max_examples=100, suppress_health_check=[HealthCheck.too_slow])
try:
    run_state_machine_as_test(StackMachine, settings=many)
except AssertionError:
    found = True
assert found
```

The model may be slow and clumsy. It must be *obviously* right. If you copy the code under test into the model, both have the same bug.

Compare as much as you can after each step. An error in the internal order may show only many steps later, and by then the example is long. An `@invariant()` runs after every rule.

### Taking control

```python verified
import random
from collections.abc import Callable


def pick_server(servers: list[str], choose: Callable[[list[str]], str] = random.choice) -> str:
    healthy = [server for server in servers if not server.startswith("down")]
    return choose(healthy)


servers = ["down-1", "b", "c"]
assert pick_server(servers, choose=min) == "b"
assert pick_server(servers, choose=max) == "c"
```

The function takes its source of chance as an argument. Production uses the default, and a test decides. The same works for the clock and for `sleep`. If you cannot change the code, replace the function with `monkeypatch.setattr`. Then test the *limits* that the specification gives, not one lucky value.

A seed (`random.seed(1)`) makes a test repeatable, too. But then it checks one arbitrary sequence, and a harmless change in the code that asks for one more number can turn it red.

### Asking a process that hangs

Pytest prints the stacks of all threads if a test takes too long:

```bash
uv run pytest -o faulthandler_timeout=5 tests/test_worker.py
```

Read the stacks from the top: the first line of each is where that thread is *now*. Then ask what it is waiting for, and who was supposed to deliver that. Sometimes the answer is a thread that is *not* in the list. It has ended, probably with an exception that nobody saw.

```python verified
import threading
from queue import Queue

queue: Queue[int] = Queue()


def worker() -> None:
    while True:
        item = queue.get()
        print(10 // item)
        queue.task_done()


threading.excepthook = lambda args: None  # keep this example quiet
thread = threading.Thread(target=worker, daemon=True)
thread.start()
for item in (5, 0, 2):
    queue.put(item)
thread.join(timeout=1)
assert not thread.is_alive()  # it died at the 0 ...
assert queue.unfinished_tasks == 2  # ... so queue.join() would wait forever
```

`task_done()` belongs into `finally`. The question behind it is the same as in [asyncio lifetimes](../../4-concurrency/asyncio-lifetimes/): who notices when this thread ends?

For a process that already runs, `py-spy dump --pid PID` shows the stacks without a restart (ecosystem). From 3.14, `python -m pdb -p PID` attaches the debugger to it [claim:pdb.attach-to-process].

## Edge cases

- **Mocks agree to everything.** `Mock().is_ready()` returns another mock, and that is true. Use `create_autospec(RealClass)`, which knows the real methods and their parameters. Misspelled assertions such as `mock.called_once()` raise `AttributeError` in newer versions [claim:mock.unknown-assertions]; `mock.is_called()` still does not.
- **Floating point.** `0.1 + 0.2 == 0.3` is false. Use `pytest.approx`.
- **Shared state.** A test that passes alone and fails with the others has a neighbor who left something behind. Fixtures with a clean-up after `yield` prevent that. `pytest -p no:randomly` and a random order plugin help to find it.
- **Digits.** `\d` in a regular expression and `str.isdigit()` accept digits from every script. If you mean 0 to 9, write `[0-9]`.
- **`re.match`** checks the beginning only. Use `re.fullmatch` if nothing may follow.
- **Too strict.** A test that compares the whole text of an error message fails when somebody corrects a comma. Check what the specification promises.
- **Function-scoped fixtures** are created once for a Hypothesis test, not once for each example. State in them carries over from example to example.

## When not to use it

- **Mocks for your own code.** A test full of mocks repeats the implementation. Use the real objects, and replace only what is slow or outside: network, clock, chance.
- **Property tests for a table of special cases.** If the rule is "these five codes mean this", write the five down.
- **A debugger for a flaky failure.** Stopping changes the timing. Log what happened, or force the interleaving as in [threads and races](../../4-concurrency/threads-and-races/).
- **Automatic retries of failed tests.** They hide exactly the failures that your users will see. If you must, count and report them.

## Sources

- [pytest: how-to guides](https://docs.pytest.org/en/stable/how-to/index.html), in particular `raises`, `parametrize` and `monkeypatch`
- [Hypothesis](https://hypothesis.readthedocs.io/en/latest/), with the chapter on stateful tests
- [faulthandler](https://docs.python.org/3/library/faulthandler.html) and [pdb](https://docs.python.org/3/library/pdb.html)
- [unittest.mock: autospeccing](https://docs.python.org/3/library/unittest.mock.html#autospeccing)
- [Mutation testing with mutmut](https://mutmut.readthedocs.io/en/latest/), to try the idea on your own project
