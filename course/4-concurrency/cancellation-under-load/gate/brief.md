# Gate: 100,000 jobs, 32 at a time

Write `ingest()`. It sends jobs from an asynchronous source to a remote service that is slow, sometimes fails, and sometimes does the work without managing to say so.

What must hold:

1. **Bounds.** At most `in_flight` sends run at once. At most `capacity + in_flight + 1` jobs have been read from the source without being finished. This holds for 100,000 jobs, so one task per job is not an option.
2. **Attempts.** Each attempt may take `attempt_timeout` seconds. After a `TransientTransportError` or a timeout, the job is tried again, up to `attempts` attempts in total. Before attempt number *n* + 1, wait `delay(n)` seconds. The caller passes `delay` so that production can add random jitter and tests need not wait.
3. **Duplicates.** A timed-out attempt may have done its work anyway. The service ignores a send if it has already seen its `key`. So every attempt for a job uses the same key, and different jobs use different keys. The source may contain the same job twice; the service must do it once.
4. **Failure.** Any other error, or a job that has used up its attempts, ends the whole batch: the other sends are cancelled and the caller gets an `ExceptionGroup`. A used-up job appears in it as a `DeliveryError`, whose `__cause__` is the last error.
5. **Unexpected cancellation.** If a send raises `CancelledError` although nobody cancelled `ingest()`, that is a failure like any other. It appears as a `DeliveryError`, without another attempt.
6. **Cancellation.** If `ingest()` is cancelled, at any moment, the cancellation reaches the caller. A long `delay` or a full queue must not hold it up.
7. **Cleanup.** When `ingest()` ends in any way, no send is running and the source has been closed.
8. **Result.** On success, return how many jobs were delivered and how many retries that took.

Afterwards, answer for yourself: the service remembers keys for one day. What happens to a job that is sent again after two days? And why can no client promise "exactly once" by itself?
