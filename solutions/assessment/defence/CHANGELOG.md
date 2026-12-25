# Changes

## 2.1.0

- New: `streamforge summary FILE --since TIME --until TIME` counts only a part of the file.
- New: `Event.time`, and the option `times=True` for `read_events` and `Event.parse`, which reads and requires it. Without the option, a field `time` is ignored as before, whatever it contains.

## 2.0.0

- Removed: `parse_event`, which was deprecated in 1.3. Write `Event.parse(line, line_number)` instead of `parse_event(line, line_number)`. Nothing else changes, neither the arguments nor the errors.
- Supported: Python 3.12 to 3.15, without warnings on any of them.

## 1.3.0

- New: `Event.parse` reads one line.
- Deprecated: `parse_event`. Use `Event.parse`, which takes the same arguments. The function goes away in 2.0.
- Reading events takes about a quarter less time, measured on CPython 3.15. The data is in the folder `performance/` of version 1.3.

## 1.2.0

- New: plugins change events. Packages declare them in the entry point group `streamforge.plugins`.
- New: `Plugin`, `load_plugin`, `discover`, `transform` and `transform_async`, with `Discovery`, `PluginError` and `TransformError`.
- New: the option `--plugin` of `streamforge summary`, and the command `streamforge plugins`.

## 1.1.0

- New: `Pipeline` fetches events by key, several at a time, with retries. `Transport`, `TransientError`, `FetchError` and `PipelineError` belong to it.

## 1.0.0

- The first release: `read_events`, `parse_event`, `summarize`, and the command `streamforge summary`.
