# Testing and debugging

**Category: ecosystem and language diagnostics.** Tests should state observable contracts. `pytest.raises` makes an expected exception part of the assertion instead of allowing a test to pass when no exception occurs.

```python verified
import pytest

def positive(value: int) -> int:
    if value <= 0:
        raise ValueError("value must be positive")
    return value

with pytest.raises(ValueError, match="positive"):
    positive(0)
assert positive(2) == 2
```

Parameterization separates cases; fixtures manage dependencies and teardown. Mock at external boundaries, not every internal call, or tests become coupled to implementation details.

For debugging, first capture a minimal reproduction and the complete traceback. `breakpoint()` enters `pdb`; `faulthandler` can dump stacks on faults or timeouts. Avoid changing several hypotheses at once.

Property-based tests are valuable for invariants such as parse/print round trips and bounded-memory batching. Concrete examples remain useful for documenting exact failure modes.
