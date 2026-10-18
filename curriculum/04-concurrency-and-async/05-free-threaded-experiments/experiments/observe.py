import sys
import sysconfig


def main() -> None:
    probe = getattr(sys, "_is_gil_enabled", None)
    if callable(probe):
        assert isinstance(probe(), bool)
    assert sysconfig.get_config_var("Py_GIL_DISABLED") in (0, 1, None)
