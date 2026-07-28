# Module 05: Decorators & Metaprogramming

## Overview & Mental Model
Decorators and Metaclasses allow Python code to **inspect, modify, or rewrite classes and functions at definition time**. A decorator wraps callable behavior, whereas a metaclass defines how classes themselves are constructed by the CPython type engine.

---

## 1. Decorator Execution Flow
Syntactic sugar:
```python
@decorator
def my_func():
    pass

# Equivalent to runtime definition assignment:
# my_func = decorator(my_func)
```

### Parameterized Decorators (Decorator Factories)
When a decorator takes arguments `@decorator(arg=val)`:
```python
def repeat(num_times):
    def decorator_repeat(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for _ in range(num_times):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator_repeat
```

---

## 2. Metaclasses (`type`)
In Python, **everything is an object, including classes**. The default class of all classes is `type`.

```
Instance (obj)  ==instantiated from==>  Class (MyClass)  ==instantiated from==>  Metaclass (type)
```

### Metaclass Class Creation Lifecycle
When a class definition (`class MyClass: ...`) is evaluated:
1. Python collects class body attributes into a dictionary (`namespace`).
2. Python invokes `Metaclass.__new__(mcs, name, bases, namespace)` to allocate the class object.
3. Python invokes `Metaclass.__init__(cls, name, bases, namespace)` to initialize class state.

```python
class Meta(type):
    def __new__(mcs, name, bases, namespace):
        # Enforce uppercase attribute names
        uppercase_ns = {k.upper() if not k.startswith("__") else k: v for k, v in namespace.items()}
        return super().__new__(mcs, name, bases, uppercase_ns)

class MyClass(metaclass=Meta):
    foo = "bar"

print(hasattr(MyClass, "FOO"))  # True!
```

---

## 3. Modern Alternative: `__init_subclass__` (Python 3.6+)
In many cases, `__init_subclass__` replaces complex metaclasses for class registration or validation when subclassing:

```python
class PluginBase:
    registry = {}
    def __init_subclass__(cls, plugin_name, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.registry[plugin_name] = cls

class AudioPlugin(PluginBase, plugin_name="audio"):
    pass
```
