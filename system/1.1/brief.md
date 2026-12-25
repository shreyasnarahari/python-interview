# streamforge 1.1: an asynchronous pipeline

Some events have to be fetched one by one, by a key, over a slow connection that sometimes fails. Add a pipeline to your 1.0. It fetches several at the same time, and it never loses an event without saying so.

Everything that 1.0 promised stays. The clients of 1.0 are tested against your new version.

## New names

- `Transport`: a protocol with one method, `async def fetch(self, key: str) -> str`. It returns one line of JSON. Users write these.
- `TransientError`: raised by a transport if another attempt may succeed.
- `Pipeline(transport, *, workers=4, capacity=8, attempts=3, timeout=1.0, retry_delay=0.1)`. All other public names of this class are methods for users: there is only `run`.
- `await pipeline.run(keys, *, operation="ingest")`: a list with one `Event` for each key, in the order of the keys. The same key may occur twice. `run` can be called again.
- `FetchError`: one key has failed. `key` and `attempts` (how many were made) are attributes, and the last error is the cause.
- `PipelineError`: the run has failed. Its cause is the `ExceptionGroup` with everything that went wrong.

## What must hold

1. At most `workers` calls of `fetch` run at the same time, and if there is enough to do, that many do. At most `capacity` keys wait in a queue. `keys` can be a generator without an end, so take keys only as needed.
2. An attempt that takes longer than `timeout` seconds is cancelled and counts as a transient failure. Only transient failures are repeated, `retry_delay` seconds later, until there were `attempts` of them.
3. Everything else ends the run: a key that has failed for good, another error of the transport, a line that is not an event, an error of `keys`. Then all other fetches are cancelled *and awaited*, and `run` raises `PipelineError`.
4. A `fetch` that raises `CancelledError`, although nobody has cancelled the run, has failed. It is a `FetchError` like any other.
5. If the caller cancels `run`, it raises `CancelledError`, at whatever moment that happens. When it does, no task and no fetch of it is running any more.
6. Each repetition is logged as a warning by the logger `streamforge`, with the operation, the key, the number of the attempt and the class of the error. What was fetched never appears in a log or in the text of an error, and neither does the text of the transport's error, which may contain it.
7. Zero workers, zero attempts, zero capacity, a timeout that is not positive and a negative delay are a `ValueError`. A transport without an asynchronous method `fetch` is a `TypeError`. Both are raised when the pipeline is created.

Do not add methods to the public class only because your tests need them. A transport of your own that you can stop and watch shows everything.

The version is `1.1.0`, and the change log says what is new.
