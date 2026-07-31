# Deep-Dive: Testing, Logging & Packaging

## 1. Executive Summary & Core Philosophy
Production-grade Python code requires robust unit testing (`pytest`), structured hierarchical logging (`logging`), and modern packaging standards (`pyproject.toml`, PEP 517/518).

---

## 2. Advanced Pytest Testing Patterns

`pytest` is the industry-standard testing framework for Python.

### A. Fixtures (`@pytest.fixture`)
Fixtures manage test setup, dependency injection, and teardown:

```python
import pytest

@pytest.fixture(scope="module")
def db_connection():
    # Setup: Initialize DB connection
    conn = connect_test_db()
    yield conn  # Test runs here
    # Teardown: Executed after all tests in module finish
    conn.close()
```

- Fixture Scopes: `function` (default), `class`, `module`, `package`, `session`.

### B. Parameterized Testing (`@pytest.mark.parametrize`)
Runs a single test function against multiple input/output tuples:

```python
@pytest.mark.parametrize("input_val, expected", [
    ("  user  ", "user"),
    ("ADMIN", "admin"),
    ("GUEST", "guest"),
])
def test_normalize_role(input_val, expected):
    assert normalize_role(input_val) == expected
```

### C. Mocking External Dependencies (`unittest.mock`)
```python
from unittest.mock import patch, MagicMock

def fetch_user_data(api_client, user_id):
    res = api_client.get(f"/users/{user_id}")
    return res.json()

def test_fetch_user_data():
    mock_client = MagicMock()
    mock_client.get.return_value.json.return_value = {"id": 1, "name": "Alice"}
    
    data = fetch_user_data(mock_client, 1)
    assert data["name"] == "Alice"
    mock_client.get.assert_called_once_with("/users/1")
```

---

## 3. Hierarchical Logging Architecture (`logging` module)

Python logging operates as a tree hierarchy based on dot-separated logger names (`app.service.user`).

```
Logger ("app.service") ---> Handlers (Console / File) ---> Formatters
                                 |
                          Log Level Filter (DEBUG, INFO, WARNING, ERROR, CRITICAL)
```

- **Propagation**: Log records bubble up to parent loggers automatically unless `logger.propagate = False`.
- **Best Practice**: Instantiated in every module using `logger = logging.getLogger(__name__)`.

```python
import logging

logger = logging.getLogger(__name__)

def process_transaction(amount):
    logger.info("Processing transaction of amount: %s", amount)
    try:
        execute_payment(amount)
    except Exception as e:
        logger.exception("Payment failed for amount: %s", amount)  # Logs stack trace automatically!
```

---

## 4. Modern Packaging Standards (`pyproject.toml`)

PEP 517 and PEP 518 standardized Python project configuration into `pyproject.toml`, replacing legacy `setup.py` scripts.

### Sample `pyproject.toml`
```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "python_interview_prep"
version = "1.0.0"
description = "80/20 Python Technical Interview Preparation System"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "pydantic>=2.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "mypy>=1.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
```
