# Deep-Dive: Decorators & Metaprogramming

## 1. Executive Summary & Core Philosophy
Metaprogramming refers to the ability of code to inspect, modify, or generate other code at runtime. Python supports metaprogramming through **Function/Class Decorators**, **Descriptors**, and **Metaclasses** (`type`).

---

## 2. Decorators Architecture

A decorator is a callable that receives a target function (or class) as an argument and returns a replacement callable.

### Syntactic Sugar Equivalent
```python
@my_decorator
def target_fn():
    pass

# Is exact runtime equivalent to:
target_fn = my_decorator(target_fn)
```

### Parameterized Decorators (Decorator Factories)
When a decorator takes arguments `@decorator(arg=val)`:
- Level 1 (Factory): Accepts decorator configuration parameters.
- Level 2 (Decorator): Accepts the target function.
- Level 3 (Wrapper): Accepts runtime arguments passed to the wrapped function.

```python
import functools

def repeat(num_times):
    def decorator_repeat(func):
        @functools.wraps(func)  # Preserves __name__, __doc__, __annotations__
        def wrapper(*args, **kwargs):
            for _ in range(num_times):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator_repeat

@repeat(num_times=3)
def greet(name):
    print(f"Hello {name}")
```

### Class Decorators vs Classes as Decorators
- **Class Decorator**: A function decorating a class (`@decorator class MyClass:`).
- **Class as Decorator**: A class that implements `__call__` to wrap a function call.

---

## 3. Metaclasses (`type`)

In Python, **everything is an object, including classes**. A class is an instance of a **metaclass**.

```
Instance (obj)  ==instantiated from==>  Class (MyClass)  ==instantiated from==>  Metaclass (type)
```

By default, the metaclass of all Python classes is `type`.

### Dynamic Class Creation via `type()`
The `type` built-in can be called with 3 arguments to dynamically construct a new class:

```python
# type(name, bases, namespace_dict)
MyDynamicClass = type(
    "MyDynamicClass",
    (object,),
    {"foo": "bar", "get_foo": lambda self: self.foo}
)

obj = MyDynamicClass()
print(obj.get_foo())  # Output: "bar"
```

### Metaclass Execution Lifecycle
When a class definition (`class Target(metaclass=Meta): ...`) is evaluated:
1. Python creates a new namespace dictionary and populates it with all class-level attributes and method definitions.
2. Python calls `Meta.__new__(mcs, name, bases, namespace)` to allocate the class object.
3. Python calls `Meta.__init__(cls, name, bases, namespace)` to initialize the created class object.

```python
class EnforceUppercaseMeta(type):
    def __new__(mcs, name, bases, namespace):
        # Intercept and modify class namespace before class creation
        uppercase_ns = {}
        for key, value in namespace.items():
            if not key.startswith("__"):
                uppercase_ns[key.upper()] = value
            else:
                uppercase_ns[key] = value
        return super().__new__(mcs, name, bases, uppercase_ns)

class APIClient(metaclass=EnforceUppercaseMeta):
    endpoint = "/v1/data"

print(hasattr(APIClient, "ENDPOINT"))  # True!
```

---

## 4. Modern Alternative: `__init_subclass__` (Python 3.6+)

Writing full metaclasses adds complexity. For class registration and validation upon inheritance, `__init_subclass__` provides a cleaner, hook-based alternative:

```python
class PluginRegistryBase:
    registry = {}

    def __init_subclass__(cls, plugin_name, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.registry[plugin_name] = cls

class AudioPlugin(PluginRegistryBase, plugin_name="audio_processor"):
    pass

class VideoPlugin(PluginRegistryBase, plugin_name="video_processor"):
    pass

print(PluginRegistryBase.registry)
# {'audio_processor': <class '__main__.AudioPlugin'>, 'video_processor': <class '__main__.VideoPlugin'>}
```
