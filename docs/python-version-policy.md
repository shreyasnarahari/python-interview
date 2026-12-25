# Python and CPython version policy

The course needs **Python 3.12 or later**. References and contracts are tested on CPython 3.12, 3.13, 3.14 and 3.15. A separate CI job runs the tests on the free-threaded builds of 3.14 and 3.15, and proves there, too, that the concurrency contracts reject known mistakes. The default development version is 3.15.

CI runs on Linux only. Nothing in the course is known to be wrong on macOS, but nobody has tested it. Tests that build packages or compile C expect the paths of Linux.

Newer features are additions, never the only way. Each one is marked with the version in which it appeared, and comes with a way that works on 3.12.

## Categories

Every statement belongs to one of these:

- **Language:** guaranteed by Python, whatever the interpreter is.
- **Standard library** (`stdlib` in claims): documented behavior of a module.
- **CPython:** observed in a certain version and build of this implementation. Bytecode, reference counting, garbage collection, identity of small objects, the GIL and free-threading belong here.
- **Ecosystem:** behavior of a tool or library from elsewhere.
- **Historical:** useful for old code, but not the style for new code.

## Claims

A statement that depends on the version or on CPython cites a claim. A claim has a source, a probe, and an expected result for each supported version. `tools/check_claims.py` runs all probes. So a statement that stops being true fails the build, and does not wait for a reader to notice.

## A new Python version

1. Add it to the matrix in `.github/workflows/ci.yml`.
2. Run `uv run --python <version> python tools/check_claims.py`. Every claim now fails, because it has no expected value for this version.
3. For each claim, look at what the probe returns, read the source, and add the version. If something has changed, correct the lessons that cite the claim. When 3.15t was added, one of 77 claims brought a surprise: threads can share the iterator of a `range` there, but still not that of a list.
4. Do the same for prediction questions that have different answers for different versions.

## Statements about the source of CPython

A link to the source names a release tag, never `main`. A claim about CPython names the function that is responsible, with `tag`, `path` and `symbol`. `tools/check_sources.py` downloads the files and looks. It runs once a week in CI and not in `validate.py`, because it needs the network.

## Measurements

A statement about speed or memory names the workload, the interpreter, the platform and the date, and can be repeated. Tests never contain a required speed. Where a gate asks for a conclusion, the learner hands in a [performance report](performance-reports.md). "Zero-copy" means that the bytes of the data are not copied; it does not mean that no Python object is created.
