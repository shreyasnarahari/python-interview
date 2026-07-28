# Module 15: Testing, Logging & Packaging

## Overview & Mental Model
Production-grade Python code requires robust unit testing (`pytest`), hierarchical logging (`logging`), and modern packaging standards (`pyproject.toml`, PEP 517/518).

---

## 1. Pytest Framework Patterns

### Fixtures (`@pytest.fixture`)
Fixtures manage setup, dependency injection, and teardown for test cases:

```python
import pytest

@pytest.fixture
def sample_db():
    db = {"users": []}
    yield db  # Test executes here
    db.clear()  # Teardown logic
```

### Parameterization (`@pytest.mark.parametrize`)
Runs a single test function against multiple input/output pairs:

```python
@pytest.mark.parametrize("a, b, expected", [
    (1, 2, 3),
    (5, 5, 10),
    (-1, 1, 0),
])
def test_addition(a, b, expected):
    assert a + b == expected
```

---

## 2. Hierarchical Logging Architecture (`logging` module)
Python logging operates as a tree hierarchy based on dot-separated names (`app.service.user`).

```
Logger (named "app.service") ---> Handlers (Console / File) ---> Formatters
                                      |
                                Log Level Filter (DEBUG, INFO, WARNING, ERROR, CRITICAL)
```

- **Propagation**: Log messages bubble up to parent loggers unless `logger.propagate = False`.
- **Best Practice**: Use `logger = logging.getLogger(__name__)` in every module.

---

## 3. Modern Packaging (`pyproject.toml`)
PEP 517 and PEP 518 standardize build isolation and build-backend specifications:

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "my_package"
version = "0.1.0"
dependencies = [
    "requests>=2.28.0",
]
```
