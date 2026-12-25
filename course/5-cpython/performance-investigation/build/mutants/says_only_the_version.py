# rejected by: test_the_real_clock_and_the_environment
import json
import os
import platform
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Measurement:
    environment: dict[str, str]
    samples: dict[str, list[float]]

    def save(self, path: Path) -> None:
        content = {"environment": self.environment, "samples": self.samples}
        path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")


def _environment() -> dict[str, str]:
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpus": str(os.cpu_count()),
        "date": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def compare[D](
    variants: Mapping[str, Callable[[D], object]],
    prepare: Callable[[], D],
    *,
    rounds: int = 10,
    clock: Callable[[], float] = time.perf_counter,
) -> Measurement:
    if len(variants) < 2 or rounds < 3:
        raise ValueError("a comparison needs at least two variants and three rounds")

    names = list(variants)
    expected: list[object] = []

    def run_once(name: str) -> float:
        function, data = variants[name], prepare()
        start = clock()
        result = function(data)
        elapsed = clock() - start
        if isinstance(result, Iterator):
            raise TypeError(f"{name} returns an iterator, which has not done its work yet")
        if not expected:
            expected.append(result)
        elif result != expected[0]:
            raise ValueError(f"{name} returns another result than {names[0]}")
        return elapsed

    for name in names:
        run_once(name)
    environment = _environment()
    samples: dict[str, list[float]] = {name: [] for name in names}
    for number in range(rounds):
        first = number % len(names)
        for name in names[first:] + names[:first]:
            samples[name].append(run_once(name))
    return Measurement(environment, samples)
