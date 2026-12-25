# Gate: five suspects

`starter/program.py` turns the events of a day into a report. It is correct, and too slow. Five colleagues have looked at it, and each of them is sure:

- **`copies`**: "`complete()` copies all defaults again for every event."
- **`pattern`**: "`clean()` has its pattern as text, so it is compiled for every event."
- **`users`**: "`user not in users` searches a list. That is quadratic. Use a set."
- **`text`**: "`report += ...` copies the whole text again and again. Collect parts and join them."
- **`list`**: "`read()` builds a list of all events, although `summarize()` needs one at a time."

All five sound right. At most one of them is worth your time. Find out which, change that and nothing else, and hand in a report that would convince the other four.

Work in this order:

1. **Generate events** as they come in: some thousands of lines, about 60 different users, and most events without tags or client.
2. **Profile** the unchanged program, and save the output as text.
3. **Test hypotheses.** Change one thing, and compare the changed program with the original. Do this for the likely one, and for at least two that you expect to fail. `Measurement.save()` from your build task writes the right format.
4. **Decide**, and change `program.py`.

Your folder must then contain:

- `program.py`, with your change. The report must be the same for every input, and events must not share anything that somebody could change. Among the functions that exist now, only one may differ. New ones are allowed.
- `report.toml`, the profile, and a JSON file for each hypothesis, as described in [performance-reports.md](../../../../docs/performance-reports.md). The `id` of each hypothesis is one of the five names above.

`uv run python tools/check_report.py work/5-cpython/performance-investigation/gate` checks the report alone. The contract also checks that your change removes the cause: it counts function calls, not seconds.

Afterwards, answer for yourself: for which input would each of the other four have been right?
