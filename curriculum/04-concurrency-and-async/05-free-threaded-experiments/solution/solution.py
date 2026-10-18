import sys
import sysconfig


def runtime_info() -> dict[str, str | bool]:
    probe = getattr(sys, "_is_gil_enabled", None)
    configured = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    enabled = bool(probe()) if callable(probe) else not configured
    return {
        "version": sys.version.split()[0],
        "gil_enabled": enabled,
        "free_threaded_config": configured,
    }
