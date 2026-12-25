# Gate: a command that starts too slowly

`report` in the starter turns a small file into one of five formats:

```bash
python -m report text rows.csv
python -m report --version
```

Shell scripts call it thousands of times, mostly with `--version` and `text`. Each call loads a database, a mail client and a web server first. There is a second complaint: a customer who asks for `excel` reads "unknown format 'excel'", although the manual describes it.

Make the start fast, and make errors visible. These two pull in opposite directions: whatever is loaded later also fails later.

**What must hold**

1. `--version` and `--help` import none of the format modules, and nothing that only a format needs. A report imports its own format and no other one.
2. What the command prints stays the same, and so do the exit codes: 2 for an unknown format or a file with a wrong number.
3. `report.FORMATS` still maps every name to a function that takes rows and returns text. It now has all five names, whether or not they can be loaded. `report.render`, `report.read` and the modules in `report.formats` stay where they are.
4. A format that cannot be loaded ends with exit code 1 and shows the real error, with the name of what is missing or the file and line that failed. This holds for any error that a module raises while it is imported, even for one that looks like a mistake of the user.
5. New: `python -m report --check` imports all formats. It prints one line for each that fails, with its name and the reason, and ends with 1. If all are fine, it ends with 0. Whoever builds the package runs this, so that a customer is not the first to notice.
6. It works on Python 3.12, so you cannot use `lazy import`. Do not change `sys.path`.

**The evidence**

Put two files next to the package: `before.txt` and `after.txt`. Each has the complete output of `python -X importtime -m report --version` for the original and for your version. The first line is a comment that you add: `# ` and then the exact Python version, the platform and the date.

`-X importtime` writes one line for each module, with the time for the module itself and the time including everything that it imports. Read it from the bottom to the top. Which line made you change something, and which one did you leave alone, although it is large?

Afterwards, answer for yourself: a server starts once and runs for weeks. Would you make the same changes there?
