# Packaging

After this unit you can turn code into a package that works on machines you have never seen, and you can prove it before you publish.

Most statements describe the packaging tools (ecosystem): `pip`, `uv`, `build` and `setuptools`. Statements about modules such as `importlib.metadata` describe the standard library. An ID in brackets marks a statement that depends on the Python version or on CPython; CI tests it on every version.

## The model

There are three things with similar names:

- **A project** is a folder with source code and a `pyproject.toml`.
- **A distribution** is a file that you publish. A *wheel* (`.whl`) is a zip archive that only has to be unpacked. A *source distribution* (sdist, `.tar.gz`) has to be built first.
- **An import package** is what you write after `import`. Its name can differ from the name of the project.

`pyproject.toml` has two parts that matter to everybody. `[build-system]` says which tool builds the project. `[project]` describes it: name, version, supported Python versions, dependencies, commands. Everything under `[tool...]` belongs to a single tool.

Installing means: unpack the wheel into `site-packages`, and create a small program for each command. Nothing else is taken along. So this is the sentence to remember: **your users do not have your project folder. They have the wheel.**

What works for you proves little, because you have more than they do: the files that are not in the wheel, the packages that you installed for another reason, and the current folder, which Python puts on the import path. All packaging bugs in this unit are a variation of that.

## Where the model stops

**Installers believe the metadata.** `requires-python` and `dependencies` are claims. No tool compares them with your code. If you import `requests` without declaring it, everything works for users who happen to have it.

**Building checks almost nothing.** A command that points to a function that does not exist is built and installed without a warning. It fails when somebody starts it.

**Not every wheel fits everywhere.** A wheel with compiled code is for one platform and one Python version. The tag in its name says so. Free-threaded builds have their own tag [claim:cpython.abi.free-threaded-tag], and need their own wheels. Pure Python packages have the tag `py3-none-any` and fit everywhere.

**A lock file is not a dependency list.** It freezes one working environment, for an application or for your tests. A library declares *ranges*, because it has to live next to other packages. If two libraries demand different exact versions of a third one, nobody can install both.

## Worked examples

### Fails: the file that stayed at home

This example creates a small project, builds it, and looks into the wheel.

```python verified
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

PYPROJECT = """
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "quotes"
version = "1.0"

[tool.setuptools.packages.find]
where = ["src"]
"""


def files_in_the_wheel(pyproject: str) -> set[str]:
    with TemporaryDirectory() as folder:
        package = Path(folder, "src", "quotes")
        package.mkdir(parents=True)
        Path(folder, "pyproject.toml").write_text(pyproject)
        (package / "__init__.py").touch()
        (package / "quotes.txt").write_text("Simple is better than complex.")
        build = [sys.executable, "-m", "build", "--wheel", "--no-isolation", folder]
        subprocess.run(build, check=True, capture_output=True)
        [wheel] = Path(folder, "dist").glob("*.whl")
        return {name for name in zipfile.ZipFile(wheel).namelist() if "dist-info" not in name}


assert files_in_the_wheel(PYPROJECT) == {"quotes/__init__.py"}  # where are the quotes?

DATA = '\n[tool.setuptools.package-data]\nquotes = ["*.txt"]\n'
assert "quotes/quotes.txt" in files_in_the_wheel(PYPROJECT + DATA)
```

The text file is next to the code, and in the project folder every test finds it. Setuptools copies Python files and leaves out everything that it has not been told about. Other build tools have other rules. So do not learn the rules by heart. **Look into the wheel:** `python -m zipfile -l dist/*.whl`.

### Finding your own files

`open("quotes.txt")` looks in the *current folder*, which is wherever the user happens to be. The path of the package is better, but the official way does not even assume that the package is a folder:

```python verified
from importlib.resources import files

text = files("email").joinpath("architecture.rst").read_text(encoding="utf-8")
assert "email" in text
```

The version is another thing that should be found and not repeated. If it is in `pyproject.toml` and in the code, one of them will be wrong some day. `importlib.metadata.version` reads it from the installed distribution. It takes the name of the *project*:

```python verified
from importlib.metadata import PackageNotFoundError, version

assert version("pytest").split(".")[0].isdigit()
try:
    version("no-such-project")
except PackageNotFoundError as error:
    assert "no-such-project" in str(error)
```

### Commands

```toml
[project.scripts]
quotes = "quotes.cli:main"
```

The installer creates a program `quotes` that does this: `from quotes.cli import main; sys.exit(main())`. So `main` takes no arguments, and what it returns becomes the exit code. `None` and `0` mean success.

A file `__main__.py` in the package makes `python -m quotes` work. It is useful if several Python versions are installed, because it says which one to use.

Importing a module must not start the program. Code at the top level runs for everybody who imports it, including test runners and documentation tools. Keep only definitions there.

### Which versions?

`requires-python` protects users of older versions: their installer skips your release and takes an older one that fits. It works only if it is true.

```python verified
from packaging.specifiers import SpecifierSet
from packaging.version import Version


def supported(text: str) -> list[str]:
    known = ("3.11.9", "3.12.0", "3.12.16", "3.15.3", "3.20.0")
    return [version for version in known if Version(version) in SpecifierSet(text)]


assert supported(">=3.12") == ["3.12.0", "3.12.16", "3.15.3", "3.20.0"]
assert supported("==3.12.*") == ["3.12.0", "3.12.16"]
assert supported(">=3.12,<3.15") == ["3.12.0", "3.12.16"]
assert supported("~=3.12") == ["3.12.0", "3.12.16", "3.15.3", "3.20.0"]
```

- **A lower limit** is a fact: you use a feature that did not exist before. New syntax does not even give your code a chance to print a message.
- **An upper limit on Python** is a guess about the future. It makes the package impossible to install on a new version, although it would probably work.
- **An upper limit on a dependency** can make sense if that project announces breaking changes with a new major version: `>=1.1,<2`.

Test the oldest and the newest version. Most problems are at the ends.

### Testing what you ship

Put the code into `src/`. Then the package cannot be imported from the project folder by accident, and a test that passes has used the installed package. For a real proof, take the tests away from the source:

```bash
uv build                                       # sdist, and the wheel from the sdist
cp -r tests /tmp/check && cd /tmp/check
uv run --no-project --isolated --with /path/to/dist/quotes-1.0-py3-none-any.whl \
    --with pytest python -m pytest
```

`uv build` and `python -m build` build the wheel from the sdist. That finds files that are missing in the sdist, too.

Then ask whether your tests would notice a broken wheel. Delete the data file from the installed package, or a command, and run them again. If they still pass, they do not test the release. A test that calls `main()` directly, for example, will never notice a wrong entry point. Start the real command in a separate process.

## Edge cases

- **`py.typed`.** Type checkers ignore the annotations of an installed package unless it contains this empty file.
- **Modules with general names.** A top-level `utils.py` in your wheel lands in `site-packages`, next to everybody else's `utils.py`. Put helpers *into* your package.
- **Tests in the wheel.** A package `tests` in `src/` or in the project folder can end up at the top level of `site-packages`. Check the list of files.
- **Changing `sys.path`** to find a module hides the problem on your machine only.
- **Test tools are not dependencies.** `[project] dependencies` is for what the code imports. Put `pytest` and `mypy` into a dependency group or an extra.
- **The current folder.** `python -m pytest` puts it on the import path, and `pytest` alone does not. Without a `src/` folder, the two can test different code.
- **`distutils`** is gone from the standard library since 3.12 [claim:stdlib.distutils.removed]. Old `setup.py` files that import it work only as long as setuptools provides a replacement.
- **A published version is final.** Package indexes do not accept the same version twice. If a release is broken, *yank* it and publish the next one. Yanked versions stay available for those who ask for exactly that version.

## When not to use it

- **For a script that only you use:** a single file with [inline metadata](https://packaging.python.org/en/latest/specifications/inline-script-metadata/) runs with `uv run script.py`, dependencies included.
- **For an application that is deployed as a container:** you still need a `pyproject.toml` and a lock file, but maybe no wheel.
- **To share code between two folders of one repository:** use a workspace, or one package.
- **`setup.py`:** new projects need it only for unusual build steps.

## Sources

- [Python packaging user guide](https://packaging.python.org/en/latest/), in particular [writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) and [src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- [Version specifiers](https://packaging.python.org/en/latest/specifications/version-specifiers/)
- [importlib.resources](https://docs.python.org/3/library/importlib.resources.html) and [importlib.metadata](https://docs.python.org/3/library/importlib.metadata.html)
- [Setuptools: data files](https://setuptools.pypa.io/en/latest/userguide/datafiles.html)
- [Distributing type information](https://typing.python.org/en/latest/spec/distributing.html)
