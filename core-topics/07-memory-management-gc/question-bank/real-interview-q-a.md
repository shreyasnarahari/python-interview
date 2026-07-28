# Topic 07 — Real Interview Questions & Answers

### Company Tags: Google, Meta

#### Q1 [Meta]: How do you programmatically trigger a full garbage collection sweep and inspect unreachable objects?
```python
import gc

# Force a full collection across Gen 0, 1, and 2
collected_count = gc.collect()
print(f"Objects collected: {collected_count}")

# Inspect objects currently tracked by the cyclic GC
tracked_objects = gc.get_objects()
print(f"Total objects tracked by GC: {len(tracked_objects)}")
```
