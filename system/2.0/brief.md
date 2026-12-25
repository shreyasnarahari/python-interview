# streamforge 2.0: break a promise, and only that one

You announced in 1.3 that `parse_event` would go away. Now it does. A major release may break something, but only what was announced. At the same time, the package has to be ready for the newest Python.

1. **`parse_event` is gone.** It is neither in `__all__` nor in the module. `Event.parse` stays.
2. **Nothing else breaks.** The clients of all earlier releases are tested against 2.0. [`contract/breaks.toml`](contract/breaks.toml) lists the tests that may fail, and must: those that use what was removed. If any other test fails, you have broken something without saying so.
3. **The newest Python has no complaints.** Run your tests and the old clients with `python -W error::DeprecationWarning -m pytest` on Python 3.15. Something in your package will not work for ever. Replace it, and keep Python 3.12 working: `Requires-Python` stays `>=3.12`.
4. **The metadata says what is supported**, with one classifier `Programming Language :: Python :: 3.x` for each version from 3.12 to 3.15.
5. **The change log has a section `## 2.0.0`** that somebody can follow who has to update: what is gone, since when it was deprecated, and what to write instead. The readme and the examples no longer use what is gone.

Before you change anything, run the old clients against 1.3 and look at the warnings. They tell you who will be surprised.
