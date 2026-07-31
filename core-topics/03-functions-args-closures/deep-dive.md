# Deep-Dive: Functions, Arguments & Closures

## 1. Executive Summary & Core Philosophy
Functions in Python are **first-class objects** (`PyFunction_Type`). They can be assigned to variables, passed as arguments, returned from other functions, dynamically attached as class attributes, and store execution state via **closures**.

---

## 2. Argument Unpacking & Function Signature Controls

### A. Flexible Arguments: `*args` and `**kwargs`
- `*args`: Collects positional arguments into a `tuple`.
- `**kwargs`: Collects keyword arguments into a `dict`.

### B. Python 3.8+ Argument Boundary Syntax (`/` and `*`)
Python allows restricting parameter passing styles in function signatures:

```python
def flex_api(pos_only, /, standard, *, kw_only):
    pass
```

1. **Positional-Only Parameters** (before `/`): MUST be passed as positional arguments. Cannot be passed as keyword arguments.
2. **Standard Parameters** (between `/` and `*`): Can be passed positionally or via keyword.
3. **Keyword-Only Parameters** (after `*`): MUST be passed as explicit `key=value` keywords.

```python
flex_api(10, standard=20, kw_only=30)      # Valid
flex_api(pos_only=10, standard=20, kw_only=30) # TypeError: pos_only is positional-only!
```

---

## 3. Scope Resolution & The LEGB Rule

When a variable name is referenced inside a function, Python searches scopes in strict linear order:

```
  [ Local ] ---> [ Enclosing ] ---> [ Global ] ---> [ Built-in ]
```

1. **Local (L)**: Names defined within the current function body or parameter list.
2. **Enclosing (E)**: Names in the local scope of any enclosing (outer) functions, from nearest to farthest.
3. **Global (G)**: Names defined at the top module level, or declared via `global`.
4. **Built-in (B)**: Built-in Python names (`len`, `ValueError`, `range`, `abs`).

### Modifying Scopes: `global` vs `nonlocal`
- `global var_name`: Forces Python to read and write `var_name` directly in the top-level module scope.
- `nonlocal var_name`: Forces Python to search the **nearest enclosing function scope** (excluding global), allowing inner closures to mutate outer state.

```python
def outer():
    count = 0
    def inner():
        nonlocal count  # Rebinds 'count' in outer() scope
        count += 1
        return count
    return inner
```

---

## 4. Closure Mechanics & Cell Objects (`__closure__`)

A **closure** is a nested function that retains access to variables from its enclosing scope even after the enclosing outer function has completed execution and exited the stack.

### How CPython Implements Closures Under the Hood
When CPython compiles a function containing enclosed free variables:
1. The compiler identifies free variables accessed by nested functions and lists them in `co_freevars` / `co_cellvars` on the function's code object (`__code__`).
2. Instead of allocating the variable directly on the execution stack frame, CPython allocates a **`PyCellObject` struct**.
3. A `PyCellObject` acts as an indirect pointer containing a reference to the target object.
4. When the outer frame pops off the stack, the inner function retains a tuple of these cell objects in its `__closure__` attribute.

```python
def make_counter(start=0):
    val = start  # Cell variable
    def inc():
        nonlocal val
        val += 1
        return val
    return inc

c = make_counter(10)
print(c.__closure__)  # (<cell at 0x...: int object at 0x...>,)
print(c.__closure__[0].cell_contents)  # 10
c()
print(c.__closure__[0].cell_contents)  # 11
```

---

## 5. The Loop Variable Capture Trap (Late Binding)

Functions defined inside loops bind to the **variable name dynamically (late binding)**, NOT its value when the function was created.

```python
# THE TRAP:
funcs = []
for i in range(3):
    funcs.append(lambda: i)

print([f() for f in funcs])  # Output: [2, 2, 2] !
# Explanation: When called, all lambdas look up 'i' in the outer loop scope, where i is now 2.

# FIX 1: Early binding via default argument
funcs = []
for i in range(3):
    funcs.append(lambda i=i: i)

print([f() for f in funcs])  # Output: [0, 1, 2]

# FIX 2: Factory function / functools.partial
from functools import partial
funcs = [partial(lambda i: i, i) for i in range(3)]
```
