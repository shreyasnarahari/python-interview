# Equality and hashing

After this unit you can decide what "the same" means for your data, and use sets and dicts so that a question about a million things takes no longer than one about ten.

Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

"Is it in there?" can be answered in two ways. A list goes through its elements and compares each one. A set or a dict *calculates* where the element must be, and looks only there.

The calculation is `hash(x)`, a whole number. The set uses it to choose a place. If something is there, `==` decides whether it is really the same. So both functions have to agree. This is the one rule of this unit:

> **If `a == b`, then `hash(a) == hash(b)`.**

The other direction does not hold. Two different objects can have the same hash by chance. That costs one more comparison and nothing else.

From the rule follows a second one: **while an object is a key, neither its hash nor its equality may change.** Otherwise it lies in the place for its old hash, and nobody will find it there. That is why lists, dicts and sets have no hash. A tuple has one if everything in it has one.

| Question | List | Set or dict |
|---|---|---|
| `x in c` | compares with up to all elements | about one comparison |
| add or remove at the end | quick | quick |
| the third element | `c[2]` | not possible |
| order | as you put it in | a dict keeps the order of insertion; a set promises none |
| elements without a hash | yes | no |

```python verified
class Counted(str):
    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        Counted.comparisons += 1
        return str.__eq__(self, other)

names = [Counted(f"user {number}") for number in range(1000)]
wanted = Counted("user 999")

assert wanted in names
in_a_list, Counted.comparisons = Counted.comparisons, 0
assert wanted in set(names)
in_a_set = Counted.comparisons
assert in_a_list == 1000
assert in_a_set < 100
```

## Where the model stops

**The hash has to be computed.** For a long text, that means reading all of it. For a large tuple, it means every element.

**The quick answer is an average.** If many keys have the same hash, a dict becomes a list. That can happen by accident with a bad `__hash__`, and on purpose with data from an attacker. For texts, Python therefore mixes a random number into the hash, which is different for each run. So never store a hash, and never rely on the order of a set.

**Equal is not always the same.** `1 == 1.0 == True`, and they have the same hash. In a set, they are one element, and the first one stays. JSON, databases and people see that differently. If your meaning of "same" is not that of `==`, build a key that has your meaning.

**Order and equality are separate.** Two dicts with the same entries are equal, whatever their order is. Two lists are not.

## Worked examples

### Fails: a key that has moved

```python verified
class Position:
    def __init__(self, row: int) -> None:
        self.row = row

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Position) and self.row == other.row

    def __hash__(self) -> int:
        return hash(self.row)

position = Position(1)
labels = {position: "start"}
assert labels[Position(1)] == "start"

position.row = 2
assert Position(1) not in labels
assert Position(2) not in labels
assert position not in labels
assert [key.row for key in labels] == [2]  # and yet it is there
```

The entry is still filed under the hash of 1. Looking for 2 goes to another place. Looking for 1 goes to the right place, where `==` then says no. No error, no warning. Which question fails depends on the size of the table, so with other numbers one of them might even succeed by luck.

There are two honest ways out. Either the object never changes, or it has no hash. A class that defines `__eq__` and no `__hash__` gets the second one for free. `@dataclass` does the same, and `@dataclass(frozen=True)` gives you the first.

### The square that hides in a line

```python verified
def shared_slow(left: list[int], right: list[int]) -> list[int]:
    return [item for item in left if item in right]

def shared_fast(left: list[int], right: list[int]) -> list[int]:
    known = set(right)
    return [item for item in left if item in known]

left, right = list(range(0, 3000, 2)), list(range(0, 3000, 3))
assert shared_slow(left, right) == shared_fast(left, right)
```

Both have one loop on the screen. But `in right` is a loop as well, so the first function makes up to `len(left) * len(right)` comparisons. With ten elements nobody notices. With a hundred thousand, it is ten billion.

Learn to see the hidden loops: `x in some_list`, `some_list.index(x)`, `some_list.count(x)`, `some_list.remove(x)`, `max(some_list)`, and `list(...)` around something in a loop. One of them inside of another loop makes a square.

The set does not replace the list here. The list gives the order, and the set answers the question. The set costs memory, and for a handful of elements it is not even faster.

### Give "the same" a name

If `==` does not mean what you need, compute a *key* for each object, and compare the keys:

```python verified
from dataclasses import dataclass

@dataclass(frozen=True)
class Book:
    title: str
    isbn: str

def key(book: Book) -> str:
    return book.isbn.replace("-", "")

books = [Book("Dune", "978-0441"), Book("DUNE", "9780441"), Book("Emma", "9780141")]
by_key: dict[str, Book] = {}
for book in books:
    by_key.setdefault(key(book), book)
assert [book.title for book in by_key.values()] == ["Dune", "Emma"]
```

A good key contains everything that makes the difference, and nothing else. Too little, and different things become one. Too much, and the same thing appears twice. Beware of gluing texts together: `"ab" + "c"` and `"a" + "bc"` are the same text. A tuple `("ab", "c")` keeps the parts apart.

For upper and lower case, use `casefold()`. It is made for comparing, and handles cases that `lower()` does not: `"ß".casefold() == "ss"`.

### Counting and choosing

```python verified
from collections import Counter
from heapq import nsmallest

votes = Counter("abracadabra")
assert votes["a"] == 5
assert votes["z"] == 0            # no KeyError, and no new entry
assert votes.most_common(1) == [("a", 5)]

tied = Counter(["pear", "fig", "pear", "fig", "apple"])
assert tied.most_common(2) == [("pear", 2), ("fig", 2)]  # in the order of appearance
by_name = nsmallest(2, tied.items(), key=lambda item: (-item[1], item[0]))
assert by_name == [("fig", 2), ("pear", 2)]
```

`most_common` says nothing about ties that you would want to rely on. Put the rule into the key: first the count, turned around by the minus sign, then the name. `heapq.nsmallest(k, ...)` gives the same result as sorting and cutting, and keeps only `k` entries in memory. Functions for the largest elements first, such as `heapq.heappush_max`, exist from 3.14 [claim:heapq.max-heap].

## Edge cases

- **`nan`** is not equal to itself, so two of them are two elements in a set. `x in [x]` is true all the same, because containers look at the identity first.
- **`bool` is an `int`.** `{True: "a", 1: "b"}` has one entry, with the key `True` and the value `"b"`. A new value does not replace the key.
- **Asking for something without a hash.** `[] in some_set` raises `TypeError`; it does not return `False`.
- **`dict.fromkeys(items)`** removes duplicates and keeps the order.
- **`frozenset`** is a set with a hash. It can be a key, and it can stand for "these elements, in any order". A dict that cannot be changed, `frozendict`, is built in from 3.15 [claim:python.frozendict.builtin].
- **Own mappings.** Inherit from `collections.abc.MutableMapping`, not from `dict`. Methods of `dict` such as `get` do not call your `__getitem__` (CPython) [claim:cpython.dict.methods-skip-overrides].
- **Equality with other types.** Return `NotImplemented` for types that you do not know. If you accept another type, its objects must have the same hash as yours, or have none.
- **`hash(-1) == hash(-2)`** (CPython) [claim:cpython.int.hash-of-minus-one]. That is allowed, and shows why nobody should compare hashes instead of objects.

## When not to use it

- **For a few elements:** a list or tuple is simpler and often faster.
- **For ranges and neighbors:** "all entries between 10 and 20" needs an order. Use a sorted list with `bisect`.
- **For nearly equal things:** two similar texts or two close numbers have entirely different hashes. Round first, or use another method.
- **`functools.lru_cache` with mutable arguments:** it needs hashable ones. Convert them at the border, or build a key.
- **To detect changes over time:** `hash()` differs from run to run. Use `hashlib.sha256` on bytes.

## Sources

- [`object.__hash__`](https://docs.python.org/3/reference/datamodel.html#object.__hash__): the rules
- [Time complexity](https://wiki.python.org/moin/TimeComplexity) of the built-in containers in CPython
- [Mapping types](https://docs.python.org/3/library/stdtypes.html#mapping-types-dict) and [set types](https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset)
- [Counter](https://docs.python.org/3/library/collections.html#collections.Counter) and [heapq](https://docs.python.org/3/library/heapq.html)
- [Modern dictionaries](https://www.youtube.com/watch?v=p33CVV29OG8), a talk by Raymond Hettinger
