# Modern Python Mastery

An executable, project-based curriculum for developers who want to move beyond interview recall toward expert Python design, debugging, concurrency, performance analysis, and packaging.

The repository separates **language semantics**, **versioned CPython internals**, and **third-party tooling**. Python 3.12+ is the baseline; the default development interpreter is CPython 3.15. See `docs/python-version-policy.md`.

## Start here

1. Read `docs/learning-path.md` for prerequisites and the six-stage sequence.
2. Use `docs/competency-map.md` to choose an entry point.
3. Complete module labs and mastery gates, then demonstrate integration through the four projects in `projects/`.
4. Use `interview/` as optional assessment after the related module, not as the core curriculum.

## Development environment

Install `uv`, then create the locked Python 3.15 environment:

```bash
uv sync --extra dev --python 3.15
```

Run all reference-solution tests and quality gates:

```bash
uv run python tools/validate.py
```

Run one learner lab, whose starter is intentionally incomplete:

```bash
uv run pytest -m exercise curriculum/01-language-semantics/01-names-objects-mutability/lab
```

The default pytest invocation excludes tests marked `exercise`; it validates reference solutions rather than pretending unfinished starter code should pass.

## Repository layout

- `curriculum/`: six stages from language semantics to expert synthesis.
- `projects/`: streaming CLI, resilient async pipeline, performance investigation, and plugin-package capstone.
- `docs/`: learning path, competencies, assessment rubrics, version policy, and authoring standards.
- `interview/`: retrieval, debugging, design review, and explicitly company-inspired scenarios.
- `tools/`: executable-example, curriculum, typing, packaging, benchmark, and full-validation checks.

## Completion standard

Reading is not mastery. `docs/assessment-rubrics.md` requires correctness, explanation, transfer, and engineering quality. The final capstone must also build and install in an isolated environment.
