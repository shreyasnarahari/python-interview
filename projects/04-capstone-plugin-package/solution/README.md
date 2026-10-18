# streamforge reference design

`streamforge` 1.0.0 demonstrates a focused plugin package rather than a general workflow framework. Its runtime uses only the standard library, and its root exports are listed explicitly in `streamforge.__all__`.

## Processing and ownership

`Pipeline` accepts `Iterable[Record]`; `AsyncPipeline` accepts `AsyncIterable[Record]`. Both take an iterable of plugins at construction, freeze that sequence as a tuple, and use the same `_process` implementation. Each result is produced only after all stages finish for one record. No input history, result buffer, executor, or worker task is retained by `stream`; `collect` intentionally materializes a result list.

The adapters own iteration while their stream is active. On exit they call the source iterator's `close` or `aclose` method when present. `collect` also closes its result stream in `finally`. A caller that stops consuming `stream` early must call `close`/`aclose`, preferably with `contextlib.closing` or `contextlib.aclosing`. Merely breaking a loop does not provide prompt deterministic cleanup in every consumption pattern.

The async adapter is sequential and does not create tasks. Consequently it applies natural backpressure and has no internal concurrency bound to tune. Plugins are synchronous in both adapters and must not block the event loop. Cancellation can interrupt async source waits, but Python cannot forcibly interrupt a synchronous transform already running.

## Failure semantics

- Bad specifications fail at `parse`; import and module-attribute exceptions are wrapped at `import` and `attribute` with the original exception as `__cause__`.
- Runtime protocol checks and explicit name/callable checks fail at `validate`. Discovery returns a tuple in specification order and never mutates a global registry.
- A plugin exception or a non-`Record` return value becomes `TransformError`. Its message identifies plugin name, `transform` stage, and zero-based record index; its `__cause__` retains the original failure. Record keys and text are not interpolated into that message.
- Only `Exception` from transforms is wrapped. `BaseException` subclasses, including cancellation and keyboard interrupts, propagate. Source iteration exceptions also propagate unchanged while cleanup runs.
- Cleanup uses normal `finally` semantics. As with context managers, a source closer that itself fails can replace an in-flight exception; closers should therefore be reliable.

## Tradeoffs

Direct module imports were chosen over entry points to keep discovery deterministic and testable without distribution installation. Sequential adapters were chosen over ordered concurrent workers to make backpressure, cancellation, and error origins easy to reason about. Runtime checks cannot prove a method's full signature, so static typing remains part of the contract and transform return values are checked at each stage.

The built-in plugins are immutable stateless objects. Applications can instead pass configured plugin instances directly to a pipeline; no registration step is needed.
