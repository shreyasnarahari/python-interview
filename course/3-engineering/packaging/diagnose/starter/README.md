# Five packages that work on their author's machine

Each folder is a small project with one command. The docstring of its module says what the command does. All five run when you start them from the source, and all five have disappointed somebody who installed them. Repair them.

| Folder | What the user reports |
|---|---|
| `data-file` | "`greetings de` ends with `FileNotFoundError`, but the file is in the repository." |
| `entry-point` | "The installation went fine. `rounding 1.23` ends with `ImportError`." |
| `source-only` | "All tests pass in the project folder. Everywhere else, `slugs` cannot find `textutils`." |
| `dependency` | "It works for my colleague. For me, `palette` says that there is no module `tinycolor`." |
| `old-python` | "pip installed `firsts` on Python 3.11. The first import is a `SyntaxError`." |

Rules:

- The names of the packages and commands stay, and so does what the commands print.
- For `dependency`: any version of `tinycolor` from 1.1 on works, and version 2 will probably break it. Say exactly that. Do not copy the library into your package.
- For `old-python`: the code stays as it is. The package must be installable on every Python that can run it, also on later ones, and on no other.
- After the repair, no package may depend on the folder in which it was built or in which its command is started.

To see what a user sees, build the wheel, look into it with `python -m zipfile -l`, and install it into an empty environment.
