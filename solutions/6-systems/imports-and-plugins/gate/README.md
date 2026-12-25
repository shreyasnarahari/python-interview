# Reference for imports-and-plugins/gate

The bottom lines of `before.txt` show `report.formats` with nearly all of the time, and below it `http.server`, `smtplib` and `sqlite3`. They are imported when a format is used now. `argparse` is large, too, but the command needs it to understand anything at all. Replacing it would save some milliseconds and cost the help text.

The loop with `except Exception: pass` had two effects. It hid a missing `openpyxl` behind "unknown format", and it would have hidden a typo in any other format in the same way. Now the names are data. What can fail is only what somebody asks for, and `--check` asks for everything.

Rejected: `importlib.util.LazyLoader` for all modules. It also delays the error to the first attribute access, which can be anywhere. An import in a function is easier to understand. With 3.15 as the minimum, `lazy import` at the top of each format would do the same job, and `--check` would still be needed.

For a server, none of this is useful. It should import everything at the start, and fail there.
