# One package, five releases

The units teach one thing at a time. Here you put them together, and then live with the result: you build a package, ship it, and change it four times without breaking the people who use it.

`streamforge` reads events from lines of JSON, fetches them, changes them with plugins, and counts them.

| Release | What is new | Units that it uses |
|---|---|---|
| [1.0](1.0/brief.md) | a command and a typed library that needs little memory | iteration, errors-and-resources, typing, packaging |
| [1.1](1.1/brief.md) | an asynchronous pipeline with a limited number of workers | asyncio-lifetimes, cancellation-under-load, observability |
| [1.2](1.2/brief.md) | plugins from other packages | imports-and-plugins, descriptors and protocols |
| [1.3](1.3/brief.md) | a decision about speed, with data, and a deprecation | performance-investigation, api-evolution |
| [2.0](2.0/brief.md) | the removal of what was deprecated, and the newest Python | api-evolution, packaging |

## How to work

```bash
uv run python tools/learn.py ship 1.0    # shows the brief and creates work/system/1.0
#  build the package in this folder
uv run python tools/learn.py ship 1.0    # tests it, up to the first problem
uv run python tools/learn.py ship 1.1    # begins with your own 1.0, if it is finished
```

To see every problem at once: `uv run pytest --subject=work system/1.0`.

If you begin a release without having finished the one before, you get the reference of that one. It works, but it is somebody else's code. Changing your own is the better exercise.

## What is tested

- **The installed package.** The contract builds your project, installs the wheel into an empty environment, and uses it there. What is only in your source folder does not count.
- **The clients.** Each release has `client_tests/`: what a user of this release has written, with public names only. These files never change. Every release is tested against the clients of all earlier ones. In 2.0, exactly the tests in [`2.0/contract/breaks.toml`](2.0/contract/breaks.toml) must fail.
- **Known mistakes.** `mutants/` has the files in which a wrong version differs from the reference.

`uv run python tools/check_system.py` runs all clients against all reference releases and prints the result as a table.

What no code can check is in the [project rubric](../docs/assessment-rubrics.md#project-rubric). Use it after 1.1 and after 2.0, best with somebody else.
