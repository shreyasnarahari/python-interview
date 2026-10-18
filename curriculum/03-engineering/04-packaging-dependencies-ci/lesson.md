# Packaging, dependencies, and CI

**Category: Python packaging ecosystem.** `pyproject.toml` configures build systems, project metadata, and development tools. Python 3.11+ includes `tomllib` for reading TOML.

```python verified
import tomllib

metadata = tomllib.loads('[project]\nname = "example"\nrequires-python = ">=3.12"\n')
assert metadata["project"]["name"] == "example"
```

A `src/` layout helps ensure tests exercise the installed package rather than an accidentally importable source directory. PEP 621 project metadata declares runtime requirements; tool-specific development groups or optional dependencies hold test and lint tools.

A lock file reproduces an environment. It does not replace thoughtful library dependency ranges, and an application lock should not become a library's forced runtime dependency set.

Build both wheel and sdist, install the wheel in an isolated environment, and run from outside the source tree. CI should repeat runtime tests, strict typing, lint, documentation examples, and package smoke tests on every supported Python version.

Standard-library modules such as `tracemalloc` and `tomllib` are not pip dependencies for supported Python versions.
