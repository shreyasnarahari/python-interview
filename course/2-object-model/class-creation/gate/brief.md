# Gate: two registries

A program has commands. Some are plain functions, others are classes with a common base. Build a registry for each kind, with the weakest tool that does the job, and defend your choice.

**1. `FunctionRegistry`**, an object. Each instance is independent.

- `@registry.register` adds a function under its name and returns **the same function**.
- A name that is taken raises `ValueError`, and the first function stays.
- `registry.names` is a sorted tuple. `registry.call(name, *args, **kwargs)` calls a function, and raises `KeyError` for an unknown name.

**2. `Handler`**, a base class. Subclasses register themselves.

- `class Upper(Handler, key="upper")` registers `Upper`. `Handler.registered()` returns a read-only mapping from keys to classes. It is a snapshot: later classes do not appear in it.
- A subclass must define `handle(self, text)` itself or inherit it from another subclass. The version in `Handler` does not count. Otherwise the class statement raises `TypeError`.
- A missing or blank key raises `TypeError`. A key that is taken by another class raises `ValueError`.
- `class Base(Handler, abstract=True)` is not registered and needs neither a key nor `handle`. Its subclasses follow the normal rules.
- **A class that was refused must leave no trace** in the registry.
- Decorators such as `@dataclass(slots=True)` throw the class away and create a *second* one with the same name and namespace, but without the keyword arguments of the class statement. The registry must accept that, and contain the final class.
- Other keyword arguments of the class statement are passed on to the next base class.

**3. `REASONS`**, a dict with three texts of at least 60 characters each:

- `"functions"`: why this tool for functions, and what would be too much?
- `"subclasses"`: why this tool for classes, and what does it cost the reader of the code?
- `"metaclass"`: what would have to be required before you would use one?

The contract checks that you got by without a metaclass. The quality of your reasons is for you, or a colleague, to judge.
