# Gate: a release that you can trust

Release version 1.1.0 of `textstats`. Copy your package from the build exercise into `work/3-engineering/packaging/gate/`, next to the `README.md` that is already there, and go on from that.

**What is new**

1. `textstats.longest_words(text: str, limit: int = 10) -> list[str]` returns the longest different words, in lower case, without the punctuation that `top_words` removes. Longer words come first, and words of the same length are in alphabetical order. Stopwords count like all others.
2. `textstats --longest FILE...` prints them, one in each line. `--top N` limits their number as well.

**What must hold**

3. Everything that version 1.0.0 promised is still true, also for callers who write `top_words(text, limit=3)`.
4. The metadata says `1.1.0`, and `CHANGELOG.md` has a section `## 1.1.0` above the one for `1.0.0`.
5. There is a folder `tests/` with tests for pytest. The contract copies *only this folder* to an empty place and runs it against the installed wheel. So the tests cannot see your source files. They use the public names from `textstats` and the command `textstats`.
6. The wheel is built from the source distribution, as a packager would do it. The tests pass on the oldest and the newest Python that you support, as far as they are installed on this machine (3.12 and 3.15).
7. **Your tests notice a broken release.** The contract damages the installed package in four ways, one at a time: the data file is missing; the command is missing; `longest_words` returns the right words in the wrong order; `top_words` ignores its limit. Your tests must fail every time.

Afterwards, answer for yourself: which mistake in a release would all of this still not find? And what would you do if you found a bug in 1.1.0 an hour after publishing it?
