"""Reference for execution-and-source/gate.

How the places can be found. For the first question, begin with the type slot: attribute access on
an ordinary object goes through tp_getattro, which is PyObject_GenericGetAttr, and that calls the
function below. For the second, search Python/bytecodes.c for UNPACK_SEQUENCE: its "specializing"
part calls the function. For the third, search Objects/listobject.c for "sort".

The case that lookup() was allowed to ignore: with suppress set, an AttributeError from __get__ is
cleared, and the caller goes on to __getattr__.

After the first few calls, the interpreter does not even call _PyObject_GenericGetAttrWithDict: a
specialized LOAD_ATTR reads the value directly. It is only chosen if the result is the same.
"""

import dis
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Answer:
    link: str
    function: str
    quote: str
    because: str


_SOURCE = "https://github.com/python/cpython/blob/v3.15.3"

ANSWERS = {
    "attribute": Answer(
        link=f"{_SOURCE}/Objects/object.c#L1893",
        function="_PyObject_GenericGetAttrWithDict",
        quote="if (f != NULL && PyDescr_IsData(descr)) {",
        because=(
            "The type is searched first. If the result has a __get__ and also a __set__ or "
            "__delete__, it is used at once. Only otherwise does the instance dictionary follow."
        ),
    ),
    "unpacking": Answer(
        link=f"{_SOURCE}/Python/specialize.c#L2604",
        function="_Py_Specialize_UnpackSequence",
        quote="if (PyTuple_GET_SIZE(seq) == 2) {",
        because=(
            "It looks at the exact type of the value: tuples and lists of the right length get an "
            "instruction of their own. For everything else, subclasses included, it calls "
            "unspecialize() and the general instruction stays."
        ),
    ),
    "sorting": Answer(
        link=f"{_SOURCE}/Objects/listobject.c#L2966",
        function="list_sort_impl",
        quote="Py_SET_SIZE(self, 0);",
        because=(
            "The list is made empty while its items are sorted elsewhere, so that a key function "
            "that changes the list cannot break the memory that is being sorted."
        ),
    ),
}


def beats_the_instance(attribute: object) -> bool:
    obj = type("Probe", (), {"x": attribute})()
    entry = obj.__dict__["x"] = object()
    return obj.x is not entry


def unpacking_instruction(values: Any, calls: int) -> str:
    # exec() makes a new code object each time. Another call of the same function would find what
    # earlier values have left behind.
    scope: dict[str, Any] = {}
    exec("def unpack(values):\n    first, second = values", scope)
    unpack = scope["unpack"]
    for _ in range(calls):
        unpack(values)
    names = [item.opname for item in dis.get_instructions(unpack, adaptive=True)]
    return next(name for name in names if name.startswith("UNPACK_SEQUENCE"))


def seen_by_key(
    values: list[int], sort: Callable[[list[int], Callable[[int], int]], object]
) -> set[int]:
    lengths: set[int] = set()

    def key(value: int) -> int:
        lengths.add(len(values))
        return value

    sort(values, key)
    return lengths
