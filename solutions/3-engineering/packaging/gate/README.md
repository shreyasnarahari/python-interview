# textstats

Count the words of a text, without the most common ones.

```bash
textstats --top 5 book.txt
textstats --longest book.txt
```

## Notes on this reference

- The tests use only what a user has: the public names and the command. They run the command as a separate process, because calling `main()` would not notice a missing entry point.
- The command is taken from the environment of the running Python, not from `PATH`. Otherwise the tests could find another installation.
- What these tests do not find: a wrong description, a forgotten changelog entry, or an upload of the wrong file. After publishing, install the package once from the index.
- A published version cannot be replaced. Yank it, so that installers avoid it, and publish 1.1.1.
