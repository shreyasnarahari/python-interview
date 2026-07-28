# Topic 10 — Real Interview Questions & Answers

### Company Tags: Amazon, Databricks

#### Q1 [Amazon]: Implement a atomic file writer context manager `AtomicFileWriter(filepath)` that writes data to a temporary file first, replacing the target file ONLY if no exceptions occur.
```python
import os
from contextlib import contextmanager

@contextmanager
def atomic_file_writer(filepath):
    temp_path = f"{filepath}.tmp"
    f = open(temp_path, "w")
    try:
        yield f
    except Exception:
        f.close()
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise
    else:
        f.flush()
        os.fsync(f.fileno())
        f.close()
        os.replace(temp_path, filepath)  # Atomic OS replace operation!

# Verification
with atomic_file_writer("test_out.txt") as f:
    f.write("Hello World")

assert os.path.exists("test_out.txt")
with open("test_out.txt") as f:
    assert f.read() == "Hello World"
os.remove("test_out.txt")
```
