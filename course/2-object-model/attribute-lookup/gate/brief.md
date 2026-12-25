# Gate: attributes of a class

`User.name` looks like `user.name`, but the object on the left is a class. Its type is a metaclass, and its own attributes have bases. So the rules are related, but not the same.

Write `class_lookup(cls, name)`. It returns what `cls.name` returns, or raises `AttributeError` as `cls.name` would.

What must hold:

1. It agrees with the interpreter for every combination of class hierarchy and metaclass hierarchy. Attributes can be plain values, functions, class methods, properties, and descriptors with any combination of `__get__`, `__set__` and `__delete__`.
2. Descriptors get the right arguments. What does `__get__` receive as the instance when the descriptor is found on the class, and what when it is found on the metaclass?
3. `__getattr__` is the last resort, and it has to be defined in the right place to count.
4. As in the build exercise, use only `type()`, `__mro__` and `__dict__`. The same shortcuts are forbidden, and you may ignore the same three cases.

Do not guess the order. Write small experiments, one for each pair of places that could compete, and derive the order from what you see. Then compare with your `lookup()`: which step is new, and which step has changed?

Afterwards, answer for yourself: `help(User)` can show a method of the metaclass that `user` does not have. Why?
