# Control flow and pattern matching

**Category: Python language semantics.** Structural pattern matching, introduced in Python 3.10, destructures values and binds names. A capture pattern such as `key` always matches; a literal or value pattern is required when a specific value is intended.

```python verified
def describe(command: list[str]) -> str:
    match command:
        case []:
            return "empty"
        case ["get", key]:
            return f"get {key}"
        case ["set", key, value]:
            return f"{key}={value}"
        case _:
            return "unsupported"

assert describe(["get", "user"]) == "get user"
assert describe(["set", "x", "1"]) == "x=1"
```

Pattern matching is not dynamic dispatch and does not replace every conditional. It is most useful when several shapes of one input model need explicit handling.

Loops also have language contracts: `else` runs when a loop is not terminated by `break`, and `return`/`raise` exits the surrounding function. Use these features only when they improve the control-flow model.
