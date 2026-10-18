# Packaging, dependencies, and CI

## Prerequisites

- Testing, logging, and typing foundations

## Outcomes

- Read and validate modern `pyproject.toml` metadata with `tomllib`.
- Distinguish runtime dependencies, development dependencies, and lock files.
- Build and install artifacts rather than treating packaging as a configuration-only topic.

## Mastery gate

Add a console entry point to a `src/` package, build its wheel and sdist, install the wheel outside the source tree, and diagnose an import that works locally only because of the current directory.
