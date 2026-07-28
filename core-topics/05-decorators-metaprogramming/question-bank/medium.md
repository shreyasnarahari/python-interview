# Topic 05 — Medium Questions

### Q1: What is the difference between `__new__` and `__init__` inside a custom Metaclass?
**Answer**:
- `Meta.__new__(mcs, name, bases, namespace)` is called **before class creation**. It allocates and returns the class object itself. It allows modifying the class name, bases, or class body attributes before the class type exists.
- `Meta.__init__(cls, name, bases, namespace)` is called **after class creation**. It initializes the created class object.

---

### Q2: How does `__init_subclass__` simplify plugin architecture compared to metaclasses?
**Answer**:
`__init_subclass__` runs automatically whenever a child subclass inherits from the base class. It avoids writing custom metaclasses (`metaclass=Meta`) while providing a clean hook for registering subclasses or validating class definitions.
