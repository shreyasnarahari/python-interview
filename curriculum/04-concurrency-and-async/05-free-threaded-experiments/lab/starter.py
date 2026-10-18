def runtime_info() -> dict[str, str | bool]:
    """Return version, gil_enabled, and free_threaded_config for the current CPython runtime."""
    raise NotImplementedError
