# Topic 15 — Hard Questions

### Q1: How do you mock an API HTTP call or external dependency using `unittest.mock.patch`?
**Answer**:
```python
from unittest.mock import patch, MagicMock

def fetch_user_name(api_client, user_id):
    res = api_client.get(f"/users/{user_id}")
    return res.json()["name"]

def test_fetch_user_name():
    mock_client = MagicMock()
    mock_client.get.return_value.json.return_value = {"name": "Alice"}
    
    name = fetch_user_name(mock_client, 42)
    assert name == "Alice"
    mock_client.get.assert_called_once_with("/users/42")
```
