# Topic 15 — Real Interview Questions & Answers

### Company Tags: Google, Amazon, Meta

#### Q1 [Google]: Write a custom Pytest fixture `mock_env` that safely overrides environment variables during a test and restores them afterwards.
```python
import os
import pytest

@pytest.fixture
def mock_env():
    old_env = dict(os.environ)
    def _set_env(**kwargs):
        for k, v in kwargs.items():
            os.environ[k] = str(v)
    yield _set_env
    os.environ.clear()
    os.environ.update(old_env)

def test_config_loader(mock_env):
    mock_env(APP_ENV="production")
    assert os.environ["APP_ENV"] == "production"
```
