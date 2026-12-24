# Project 4 — Capstone plugin package

Build `streamforge`, an installable Python 3.12+ package for ordered, streaming record transforms. The reference implementation is deliberately small: explicit plugin imports, immutable values, one shared transform path, and sequential sync/async adapters.

## Contract

- Process `Record(key, text)` values incrementally into `Result(key, text)` values without retaining the input stream.
- Accept plugins through a typed protocol with a non-empty string `name` and `transform(record) -> Record` method. Apply stages in the supplied order and preserve input order.
- Discover explicit `module:attribute` specifications with `importlib`. Return plugins in specification order and do not use a mutable process-global registry.
- Raise discovery errors that identify the specification and `parse`, `import`, `attribute`, or `validate` stage. Preserve import and lookup exceptions as causes.
- Raise `TransformError` for plugin failures, including plugin name, transform stage, and zero-based record index. Chain the original exception; do not include record payloads in the new message.
- Provide synchronous and asynchronous adapters with equivalent transform semantics. Empty input and an empty plugin sequence are valid.
- Close source iterators that provide `close`/`aclose` when iteration finishes, fails, is closed by the consumer, or is cancelled. `collect` methods close their own result streams; consumers ending a `stream` early must close it themselves.
- Propagate `asyncio.CancelledError` and source exceptions unchanged. Do not create unbounded tasks or buffers.
- Export only the deliberate root API, include `py.typed`, and set both distribution and `streamforge.__version__` versions to `1.0.0`.

## Architecture decisions

- `solution/src/streamforge/models.py` contains frozen, slotted values and the runtime-checkable plugin protocol.
- `discovery.py` imports each explicit specification and validates its object. Entry points are intentionally omitted: direct imports make ordering and failure origins clear and need no installed third-party packages.
- `pipeline.py` owns the shared per-record transform logic. Sync and async adapters differ only in iteration and resource cleanup.
- Processing is sequential. This gives natural backpressure, deterministic ordering, and at most one active record per adapter; concurrency is not needed for the contract.
- `builtins.py` provides stateless `strip` and `uppercase` plugin objects for examples and discovery tests. Pipelines receive plugin sequences directly, so these objects are not a registry.

```python illustrative
from streamforge import Pipeline, Record, discover_plugins

plugins = discover_plugins(
    ["streamforge.builtins:strip", "streamforge.builtins:uppercase"]
)
results = Pipeline(plugins).collect([Record("greeting", " hello ")])
assert results[0].text == "HELLO"
```

The asynchronous adapter uses the same synchronous, non-blocking plugins over an `AsyncIterable[Record]`. It does not offload blocking plugin work to threads.

## Run and build

From the repository root:

```bash
uv run --python 3.15 --no-sync python -m pytest -q projects/04-capstone-plugin-package
uv run --python 3.15 --no-sync ruff check projects/04-capstone-plugin-package
MYPYPATH=projects/04-capstone-plugin-package/solution/src uv run --python 3.15 --no-sync mypy --config-file pyproject.toml --strict projects/04-capstone-plugin-package/solution/src
uv run --python 3.15 --no-sync python -m build --no-isolation projects/04-capstone-plugin-package/solution
```

Run the intentionally incomplete learner exercises with `uv run --python 3.15 --no-sync python -m pytest -m exercise projects/04-capstone-plugin-package/starter`. They should pass only after the starter is completed. See `solution/README.md` for detailed failure and ownership semantics.

## Evidence expected from learners

- Passing exercise tests plus additional tests for invalid contracts, empty input, lazy consumption, deterministic stage/record order, and sync/async equivalence.
- A failure test proving that plugin/stage/index context is present, the original exception is `__cause__`, and record payloads are not copied into the wrapper message.
- An async cancellation or failure test using events/gates, not sleeps, that proves source cleanup and no leaked tasks.
- A short explanation of iterator ownership and why the implementation is streaming and bounded.
- Successful wheel and sdist builds, an isolated wheel import proving `streamforge.__version__ == "1.0.0"`, and confirmation that the wheel contains `py.typed`.
- Strict mypy and Ruff results for the learner implementation. No network services or wall-clock performance claims are required.

## Mastery extensions

1. Add `importlib.metadata` entry-point discovery while retaining explicit specification order, deterministic duplicate handling, and tests using fake entry points rather than installed plugins.
2. Add bounded concurrent async transforms with ordered result emission. Demonstrate backpressure, fail-fast cancellation, and cleanup using deterministic gates; compare the complexity with the sequential reference.
3. Add validated immutable plugin configuration and a non-commutative built-in transform set. Explain how configuration errors differ from import, contract, and per-record failures.
