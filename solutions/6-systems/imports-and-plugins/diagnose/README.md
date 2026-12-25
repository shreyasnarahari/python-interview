# Reference for imports-and-plugins/diagnose

**1. A circle.** `customers` needs `Order` while it is being loaded, and `orders` needs `Customer`. If `orders` comes first, it runs up to its last import, and `Order` exists already when `customers` asks for it. If `customers` comes first, `orders` asks a module that has not got further than its imports. Moving the import to the end of the file made one of the two orders work, and hid the problem.

`Order` needs the name `Customer` only for its annotation, and `example_orders()` needs both classes. So the function has moved to a module above them, and the annotation is for type checkers only. Now the arrows point in one direction.

**2. Two copies.** `python -m shop.app` runs the file as a module with the name `__main__`. When `reports` imports `shop.app`, there is no module with this name yet, so the file is loaded a second time. Each copy has its own `COMMANDS`; `reports` fills one, and `main()` reads the other. The registry now has a module of its own, which nobody starts.

**3. A shadow.** `python -m` puts the current folder first in `sys.path`. So `import calendar` in the standard library finds our file. It is inside the package now, where it has the full name `shop.months`. Any other name at the top level would work today, and might be taken by a library tomorrow.
