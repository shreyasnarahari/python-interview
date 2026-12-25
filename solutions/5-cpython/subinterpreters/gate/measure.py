"""How the data of this decision was made. Run it once with each build.

    PYTHONPATH=<folder of workloads.py> python measure.py <runner> <build> [workload ...]

The runner is the file with compare() from the unit performance-investigation, and run() is that of
the build task. Every sample includes the start and the end of the pool.

The folder has to be in PYTHONPATH. A change of sys.path in this file would not reach the other
interpreters: each of them begins with the path that the process was started with.
"""

import importlib.util
import sys
from functools import partial
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent


def load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = sys.modules[name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    import workloads

    parallel = load(HERE.parent / "build.py", "parallel")
    runner = load(Path(sys.argv[1]), "runner")
    for name, work in workloads.workloads().items():
        if sys.argv[3:] and name not in sys.argv[3:]:
            continue
        ways = {
            way: partial(parallel.run, way, work.function, workers=work.workers)
            for way in parallel.WAYS
        }
        found = runner.compare(ways, partial(list, work.items), rounds=12)
        found.save(HERE / f"{name}-{sys.argv[2]}.json")
