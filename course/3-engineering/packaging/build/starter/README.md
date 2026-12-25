# textstats

This folder contains a script that somebody wrote in an afternoon. It works, as long as you start it in this folder. Turn it into a package that others can install.

Change this folder as you like. The checks build it, install the wheel into an empty environment, and use it from another folder. They never see your source files.

What must hold:

1. The project is called `textstats`, has the version `1.0.0`, needs Python 3.12 or later, has no dependencies, and has a description of one line.
2. `from textstats import top_words` works. The function returns what it returns now. Importing prints nothing, does not look at `sys.argv`, and does not need any file in the current folder.
3. `textstats.__version__` is the version of the installed package. The number is written in one place only, and that is not a Python file.
4. `textstats FILE...` prints the words of each file, as the script does. `--top N` limits the number of words for each file; the default is 10. Without a file, it reads from standard input.
5. For a file that does not exist, the command prints a message with its name to standard error, prints no traceback, and ends with exit code 1.
6. `python -m textstats` does the same as the command.
7. Type checkers use the annotations of the installed package. They know that the result of `top_words` is a `list[tuple[str, int]]`, and reject `top_words(5)`.
8. The wheel contains the package `textstats` and nothing else: no tests, and no other modules at the top level.
