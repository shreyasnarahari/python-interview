"""How the numbers of this report were made. Compile mask_native.c first.

    python experiments.py profile <folder of workload.py> <folder of the module> > profile.txt
    python experiments.py measure <folder of workload.py> <folder of the module> <runner>

The runner is the file with compare() from the unit performance-investigation.
"""

import functools
import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), *sys.argv[2:4]]

import mask_ctypes  # noqa: E402
import mask_native  # noqa: E402
import mask_python  # noqa: E402
import workload  # noqa: E402

Mask = Callable[[bytes, bytes], bytes]
SIZES = {
    16: 2_000,
    1_048_576: 1,
}  # calls for each sample; one short call is too quick for the clock
KEY = b"\x01\x80\xff\x10"


def translate(data: bytes, key: bytes) -> bytes:
    """Another way without native code: every fourth byte goes through the same table."""
    result = bytearray(len(data))
    for position in range(4):
        table = bytes(number ^ key[position] for number in range(256))
        result[position::4] = data[position::4].translate(table)
    return bytes(result)


def program(mask: Mask) -> Callable[..., int]:
    return lambda received: workload.serve(mask, received)


def repeated(mask: Mask, calls: int) -> Callable[..., bytes]:
    def run(data: bytes) -> bytes:
        for _ in range(calls):
            result = mask(data, KEY)
        return result

    return run


if __name__ == "__main__":
    received = workload.messages()
    if sys.argv[1] == "profile":
        import cProfile

        cProfile.run("workload.serve(workload.mask_slowly, received)", sort="tottime")
        raise SystemExit

    spec = importlib.util.spec_from_file_location("runner", sys.argv[4])
    assert spec is not None and spec.loader is not None
    runner = importlib.util.module_from_spec(spec)
    sys.modules["runner"] = runner
    spec.loader.exec_module(runner)

    masks: dict[str, Mask] = {
        "slow": workload.mask_slowly,
        "python": mask_python.mask,
        "translate": translate,
        "ctypes": mask_ctypes.load(mask_native.__file__),
        "c": mask_native.mask,
    }
    for name, (baseline, candidate) in {
        "integers": ("slow", "python"),
        "translate": ("python", "translate"),
        "ctypes": ("python", "ctypes"),
        "extension": ("python", "c"),
    }.items():
        pair = {each: program(masks[each]) for each in (baseline, candidate)}
        runner.compare(pair, lambda: received, rounds=30).save(HERE / f"{name}.json")

    samples: dict[str, list[float]] = {}
    for size, calls in SIZES.items():
        functions = {name: repeated(masks[name], calls) for name in ("python", "ctypes", "c")}
        found = runner.compare(functions, functools.partial(bytes, size), rounds=30)
        for name, values in found.samples.items():
            samples[f"{name} {size}"] = [value / calls for value in values]
    runner.Measurement(found.environment, samples).save(HERE / "costs.json")
