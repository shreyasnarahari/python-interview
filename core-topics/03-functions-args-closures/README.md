# Module 03: Functions, Arguments & Closures

## Overview & Mental Model
Functions in Python are **first-class objects**. They can be assigned to variables, passed as arguments, returned from other functions, and store internal execution state via **closures**.

---

## Key Concepts

### 1. The LEGB Scope Resolution Rule
When a variable name is referenced inside a function, Python searches scopes in the strict order:
1. **L**ocal: Defined inside the current function/lambda.
2. **E**nclosing: Defined in enclosing/outer functions (closures).
3. **G**lobal: Defined at the top level of the current module.
4. **B**uilt-in: Pre-loaded Python built-ins (`len`, `range`, `abs`).

```
  [ Local ] ---> [ Enclosing ] ---> [ Global ] ---> [ Built-in ]
```

### 2. `global` vs `nonlocal`
- `global var`: Declares that `var` belongs to the top-level module scope.
- `nonlocal var`: Declares that `var` belongs to the nearest **enclosing** function scope (excluding global). Essential for stateful closures.

### 3. Closures Internals (`__closure__`)
A closure occurs when an inner function references a variable defined in an outer enclosing scope, and the outer function returns the inner function.

CPython stores captured enclosing variables in the inner function's `__closure__` tuple containing **cell objects**:

```python
def make_counter():
    count = 0  # Free variable
    def counter():
        nonlocal count
        count += 1
        return count
    return counter

c = make_counter()
print(c.__closure__[0].cell_contents)  # Prints 0
c()
print(c.__closure__[0].cell_contents)  # Prints 1
```

---

## Common Interview Traps
1. **Late Binding in Closures (The Loop Variable Trap)**:
   Functions created inside a loop bind to the *variable name*, not its current value when the loop runs.
   ```python
   # Trap:
   funcs = [lambda: i for i in range(3)]
   print([f() for f in funcs])  # Prints [2, 2, 2] !
   
   # Fix (Early binding via default arg):
   funcs = [lambda i=i: i for i in range(3)]
   print([f() for f in funcs])  # Prints [0, 1, 2]
   ```
