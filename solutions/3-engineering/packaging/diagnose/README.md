# Reference for packaging/diagnose

| Folder | Cause | Repair |
|---|---|---|
| `data-file` | Setuptools puts only Python files into a wheel. | Name the file in `package-data`. |
| `entry-point` | The metadata points to a function `run` that does not exist. Nobody checks that when building. | Point to `main`. |
| `source-only` | `textutils.py` is next to the package, not in it. In the project folder, Python finds it because the current folder is on `sys.path`. | Move it into the package and import it from there. |
| `dependency` | The import is not mentioned in the metadata. The author had the library installed for another reason. | Declare `tinycolor>=1.1,<2`. A library declares ranges. An exact version would conflict with other packages. |
| `old-python` | `def first[T]` is a syntax error before 3.12, but the metadata promises 3.9. | `requires-python = ">=3.12"`. Then installers refuse, or choose an older release. No upper limit: nobody knows that a future version will fail. |

The common cause is that nobody had ever used the wheel. A check that builds it, installs it into an empty environment and starts the command would have found all five.
