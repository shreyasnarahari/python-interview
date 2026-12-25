# Three symptoms, three causes

`shop` is a small command. It is started in this folder:

```bash
python -m shop.app commands
python -m shop.app total 2026-12
python -m shop.app newsletter "Fri, 25 Dec 2026 10:00:00 +0000"
```

1. `python -c "import shop.orders"` works. `python -c "import shop.customers"`, with nothing imported before, raises an `ImportError`. Which one works seems to depend on the weather.
2. `commands` should print the names of all commands, in alphabetical order. It prints nothing. `total` and `newsletter` are unknown, although `shop/reports.py` registers them, and a `print()` there shows that it does.
3. Once the second problem is solved, `newsletter` ends with an `AttributeError` in a module of the standard library.

Repair the project, in this folder.

- Every module can be imported first, in a fresh interpreter.
- The three commands work, and so does a `python -m shop.app` with an unknown command: it names the commands that exist, and its exit code is 2.
- Everything that is public keeps its name and its place: `Customer` in `shop.customers`, `Order` in `shop.orders`, `register` and `COMMANDS` importable from `shop.app`, `total` and `newsletter` in `shop.reports`, and the function `month_name` for the reports. Only the module with `month_name` may move.
- Do not hide an error, change `sys.path` or `sys.modules`, or import anything by its name as text.

`python -v -c "import ..."` shows which file every module comes from. In a program, look at `__name__` and `__file__`.
