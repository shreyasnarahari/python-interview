# Names and calls

After this unit you can say, for any line of Python, which objects exist, which names refer to them, and who will notice a change.

Everything here is guaranteed by the language, unless it is marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

A name is a label, not a box. `a = [1]` creates a list and sticks the label `a` on it. `b = a` sticks a second label on the *same* list. Nothing is copied.

There are two things that you can do, and they look alike:

- **Bind** a name: `a = ...`, `for a in ...`, `def a`, `import a`, and passing an argument. It moves one label. Other labels stay where they are.
- **Change** an object: `a.append(2)`, `a[0] = 5`, `a.x = 1`. Everybody who has a label on this object sees the change.

Containers contain labels, too. A list does not contain numbers, but references to them. So "copying a list" makes a new list with the same references inside. That is a *shallow* copy.

**A call binds the parameters to the arguments**, just like `=`. The function can change the object, and the caller sees it. The function can bind the parameter to something else, and the caller sees nothing.

```python verified
def grow(items: list[int]) -> None:
    items.append(3)  # changes the caller's list
    items = [0]  # binds the local name to another list
    items.append(9)  # nobody else will ever see this one


numbers = [1, 2]
grow(numbers)
assert numbers == [1, 2, 3]
```

So the useful question about any code is not "is this passed by value or by reference?". It is **"who else has a reference to this object, and may I change it?"**

## Where the model stops

**`+=` does both.** `a += b` asks the object to change itself, and then binds the name to the result. A list changes itself. A tuple, a text or a number cannot, so `a` gets a new object.

**A function is an object as well**, with labels of its own. Default values are created when `def` runs, once, and then belong to the function. All calls share them.

**An inner function does not remember values. It remembers variables.** If a function uses a name of the function around it, both share the variable through a *cell*. The value is looked up when the inner function *runs*.

**`==` and `is` ask different questions.** `==` asks whether the values are equal, `is` whether it is one object. Small integers are often shared (CPython), but which ones differs between versions [claim:cpython.int.shared-objects]. Never rely on that. Use `is` for `None` and for marker objects of your own.

## Worked examples

### Fails: three functions, one variable

```python verified
from collections.abc import Callable


def make_buttons(labels: list[str]) -> list[Callable[[], str]]:
    buttons = []
    for label in labels:

        def press() -> str:
            return f"you pressed {label}"

        buttons.append(press)
    return buttons


yes, no, cancel = make_buttons(["yes", "no", "cancel"])
assert yes() == "you pressed cancel"
assert yes.__closure__[0] is no.__closure__[0]  # the same cell
```

There are three functions, but only one variable `label`. The loop binds it three times, and the functions read it after the loop, when it is `"cancel"`.

Each *call* of a function creates new variables. So the repair is a function that is called once for each label:

```python verified
from collections.abc import Callable


def make_button(label: str) -> Callable[[], str]:
    def press() -> str:
        return f"you pressed {label}"

    return press


yes, no = [make_button(label) for label in ("yes", "no")]
assert (yes(), no()) == ("you pressed yes", "you pressed no")
assert yes.__closure__[0] is not no.__closure__[0]
```

The same mechanism is useful on purpose. Two inner functions that share a variable have a private state, and nobody else can reach it. An inner function can *change* an object from outside without further ado. To *bind* the outer name again, it needs `nonlocal`; otherwise the assignment creates a local variable.

### How deep is a copy?

```python verified
import copy

team = {"name": "blue", "members": ["ada"]}
shallow = team.copy()
deep = copy.deepcopy(team)

team["members"].append("bo")
team["name"] = "red"
assert shallow == {"name": "blue", "members": ["ada", "bo"]}  # shares the inner list
assert deep == {"name": "blue", "members": ["ada"]}
```

`dict(x)`, `list(x)`, `x[:]`, `x.copy()`, `{**x}` and `dataclasses.replace(x)` are all shallow: a new object outside, the same objects inside.

`deepcopy` is rarely the answer. It also copies what should be shared, such as a cache or a large payload. It fails for objects that cannot be copied, such as locks and open files. And it keeps connections: if one list is in two places, the copy has one new list in two places as well. Most of the time you know which level will be changed. Copy exactly the containers on the way there, and leave the rest shared.

### Changing nothing is easier

```python verified
def with_tag(article: dict[str, list[str]], tag: str) -> dict[str, list[str]]:
    return {**article, "tags": [*article["tags"], tag]}


old = {"title": ["Hello"], "tags": ["new"]}
new = with_tag(old, "python")
assert old["tags"] == ["new"]
assert new["tags"] == ["new", "python"]
assert new["title"] is old["title"]  # shared, and nobody minds
```

If nobody ever changes an object, it does not matter who shares it. A function that returns a new version needs no comment about what it does to its argument. And the check "has this part changed?" becomes `new["title"] is not old["title"]`.

### Which parameter gets what

```python verified
import inspect


def send(to, /, text, *copies, urgent=False, **headers):
    return to, text, copies, urgent, headers


assert send("a", "hi", "b", urgent=True, x=1) == ("a", "hi", ("b",), True, {"x": 1})
assert send("a", text="hi", to="somebody else")[4] == {"to": "somebody else"}

kinds = [str(p.kind) for p in inspect.signature(send).parameters.values()]
assert kinds == [
    "POSITIONAL_ONLY",
    "POSITIONAL_OR_KEYWORD",
    "VAR_POSITIONAL",
    "KEYWORD_ONLY",
    "VAR_KEYWORD",
]
```

- Before `/`: only by position. The caller cannot use the name, so you can still change it. That also keeps the name free for `**headers`.
- After `*`: only by name. `send("a", "hi", True)` could not say what `True` means.
- A position cannot be left out. To give the second positional-only parameter, you must give the first, too.

`inspect.signature` describes these rules as data. Its method `bind` finds out whether a call would work without making it.

## Edge cases

- **Mutable defaults.** `def f(items=[])` has one list for all calls. Use `None`, or an immutable default such as `()`. Watch out for `items or []`: it also replaces an *empty* list that the caller passed on purpose.
- **Is `None` a value?** If callers can pass `None` with a meaning, "not given" needs a marker of its own: `_MISSING = object()`, compared with `is`.
- **`True == 1 == 1.0`.** They are equal and have the same hash. If the difference matters, compare the types as well.
- **`nan != nan`.** But lists compare identity first, so `[x] == [x]` is true for one `nan` object `x`.
- **`locals()`** in a function returns a snapshot. Since 3.13, every call gives a new one [claim:python.locals.new-snapshot]. Changing it does not change the variables, on any version.
- **Comprehensions** have a scope of their own. Their loop variable does not leak, unlike that of a `for` loop.
- **`from module import name`** binds a second label. If the module later binds its own name to something else, yours stays as it is.
- **Errors in the function and errors in the call** are both `TypeError`. If you catch `TypeError` around a call to find out whether the arguments fit, you also swallow real bugs inside.

## When not to use it

- **Closures with much state:** if there are more than two or three functions around one variable, write a class. It has a `repr`, and a debugger can show it.
- **Copying as a reflex.** A copy at every step hides that nobody has decided who owns the data. Decide it once: either the caller must not touch the object any more, or the function makes one copy at the border.
- **Mutable arguments as results:** `fill(result)` is less clear than `result = compute()`.
- **`global`:** pass the object, or put it into an instance.

## Sources

- [Facts and myths about Python names and values](https://nedbatchelder.com/text/names.html) by Ned Batchelder
- [Data model: objects, values and types](https://docs.python.org/3/reference/datamodel.html#objects-values-and-types)
- [Execution model: naming and binding](https://docs.python.org/3/reference/executionmodel.html#naming-and-binding)
- [Why did changing list "y" also change list "x"?](https://docs.python.org/3/faq/programming.html#why-did-changing-list-y-also-change-list-x)
- [inspect.Signature](https://docs.python.org/3/library/inspect.html#introspecting-callables-with-the-signature-object)
