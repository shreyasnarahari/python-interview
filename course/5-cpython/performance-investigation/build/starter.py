"""Compare several ways of doing the same thing, so that the comparison is fair."""

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Measurement:
    """Raw samples in seconds for each variant, and where they come from.

    environment maps names to text: "python" (version), "compiler" (that built Python), "gil" ("on"
    or "off", at this moment), "platform", "cpus", and "date" in ISO format, with a time zone.
    """

    environment: dict[str, str]
    samples: dict[str, list[float]]

    def save(self, path: Path) -> None:
        """Write a JSON object with the keys "environment" and "samples"."""
        raise NotImplementedError


def compare[D](
    variants: Mapping[str, Callable[[D], object]],
    prepare: Callable[[], D],
    *,
    rounds: int = 10,
    clock: Callable[[], float] = time.perf_counter,
) -> Measurement:
    """Time every variant once per round.

    - Every call of a variant gets its own data from prepare(), because a variant may change it.
    - Only the variant itself is timed. Preparing data and checking results are not. So the clock
      is read exactly twice for each timed call.
    - In each round, every variant runs once. The order changes: in any len(variants) rounds in a
      row, each variant is once in each position. So neither a slow moment of the machine nor
      whatever the variant before has left behind hits always the same one.
    - One complete round comes first as a warm-up. It gives no samples.
    - All results are compared with the first one, also those of the warm-up. If one differs,
      raise ValueError with the name of the variant. Two different things cannot be compared.
    - A result that is an iterator has not done its work yet. Raise TypeError with the name of the
      variant.
    - Raise ValueError if there are fewer than two variants or fewer than three rounds.
    - Errors of a variant are not hidden.
    """
    raise NotImplementedError
