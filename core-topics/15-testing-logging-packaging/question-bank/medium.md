# Topic 15 — Medium Questions

### Q1: How do `pytest` fixtures handle setup and teardown logic?
**Answer**:
By using the `yield` statement. Code before `yield` runs during test setup; code after `yield` runs during test teardown even if test assertions fail.

```python
@pytest.fixture
def temp_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("data")
    yield f
    # Teardown logic runs after test finishes
```

---

### Q2: What is `pyproject.toml` (PEP 518) and why has it replaced `setup.py` as the primary packaging standard?
**Answer**:
`pyproject.toml` provides a declarative, tool-agnostic configuration file that specifies build dependencies (`[build-system]`) *before* running any installation scripts, preventing dependency bootstrap failures.
