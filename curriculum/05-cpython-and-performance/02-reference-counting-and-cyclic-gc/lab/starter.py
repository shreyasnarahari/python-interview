def collect_cycle() -> tuple[int, bool]:
    """Create an unreachable cycle and return (gc.collect() result, weakref_cleared)."""
    raise NotImplementedError
