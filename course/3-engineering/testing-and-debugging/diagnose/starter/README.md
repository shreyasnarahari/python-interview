# Three symptoms in one test suite

1. **"Sometimes red."** `test_delays_are_random_but_grow` fails now and then. The team has got used to starting it again.
2. **"Always green."** Somebody removed the check of the address by mistake. No test failed.
3. **"Never ends."** `test_a_failure_does_not_stop_the_others` hangs. There is no error message.

Repair `test_mailer.py`, and `mailer.py` where the code is wrong. The docstring of `mailer.py` is the specification, and it is right.

What must hold:

- `mailer.py` keeps its public names: `check_address`, `retry_delay`, and `Outbox` with `send`, `close` and `failures`. It does what its docstring says.
- Your tests pass every time, whatever numbers the module `random` produces.
- Your tests fail if the check of the address is missing, if the delay does not grow with the attempt or leaves its limits, or if failures are not reported.
- No test is skipped.

For the third symptom, do not guess. Run the test with `uv run pytest -o faulthandler_timeout=3`, and read which line each thread is on. One of the threads that you expect is missing. Why?
