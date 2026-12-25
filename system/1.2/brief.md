# streamforge 1.2: plugins

People want to change events before they are counted: hide numbers, correct levels, shorten texts. You cannot write all of this yourself. From 1.2 on, another package can bring a plugin, and it is there as soon as it is installed.

Everything that 1.0 and 1.1 promised stays. Their clients are tested against your new version.

## New names

- `Plugin`: a protocol. A plugin has a `name`, a string that is not blank, and a method `transform(event)` that returns an `Event`.
- `load_plugin(spec)`: returns one plugin. `spec` is the name of an installed plugin, such as `"strip"`, or says where the object is: `"package.module:attribute"`.
- `discover()`: looks for all installed plugins and loads them. The result is a `Discovery` with two mappings that nobody can change: `plugins` from names to plugins, and `failures` from names to `PluginError`. Both use the name under which a plugin was declared, and are sorted by it.
- `PluginError`: has the attributes `spec` and `stage`. The stage is `"parse"` (the text is no valid spec), `"find"` (there is no such name, or more than one package claims it), `"import"`, `"attribute"` or `"validate"` (the object is not a plugin). For `"import"` and `"attribute"`, the original error is the cause.
- `transform(events, plugins)`: an iterator over the events, after each has gone through all plugins in the given order.
- `transform_async(events, plugins)`: the same for an asynchronous iterable. Plugins stay ordinary, synchronous objects.
- `TransformError`: a plugin has failed. `plugin` is its name, `position` the number of the event, beginning with 0. The original error is the cause.

## Installed plugins

- A package declares its plugins as entry points in the group `streamforge.plugins`. The entry point refers to the plugin object itself.
- Your own package declares two: `strip` removes spaces at both ends of the message, `uppercase` changes it to upper case.
- A plugin that cannot be loaded must not affect any other, nor a command that does not use it. Nothing is imported before somebody asks for it.
- The result must not depend on the order in which packages were installed.
- `KeyboardInterrupt` and the like are not the fault of a plugin, and go through.

## Streams

- An event is taken from the source only when somebody asks for the next result.
- If a plugin returns anything else than an `Event`, that is a `TransformError`, too, with a `TypeError` as the cause.
- The text of a `TransformError` has the plugin and the position, and never the event.
- Errors of the source come through as they are.
- If the source has a method `close` (or `aclose` for the asynchronous one), it is called when the stream has ended, has failed, has been closed by the caller, or was cancelled.

## The command

- `streamforge summary FILE --plugin NAME`: can be repeated. The plugins are applied in this order. A plugin that cannot be loaded or that fails ends with exit code 1 and one line that names it.
- `streamforge plugins`: one line for each installed plugin, sorted by name: `strip: ok`, or for example `redact: import: ModuleNotFoundError: No module named 'regex'`. The exit code is 1 if one of them has failed.
