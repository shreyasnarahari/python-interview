# textstats

Count the words of a text, without the most common ones.

```bash
textstats --top 5 book.txt
```

## Notes on this reference

- The code is in `src/`, so it cannot be imported by accident from the project folder. A test that passes has used the installed package.
- `importlib.resources` finds the data file wherever the package is installed, and `importlib.metadata` reads the version from the metadata.
- `py.typed` is an empty file. Without it, type checkers ignore the annotations of an installed package.
- The command returns its exit code from `main()`. The generated script passes it to `sys.exit()`.
