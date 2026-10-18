from collections.abc import Iterable


def parse_slow(lines: Iterable[str]) -> dict[str, int]:
    values: dict[str, list[int]] = {}
    for line in lines:
        key, raw_value = line.rstrip("\n").split("=")
        values.setdefault(key, []).append(int(raw_value))
    return {key: sum(items) for key, items in values.items()}


def parse_fast(lines: Iterable[str]) -> dict[str, int]:
    """Match parse_slow without retaining every integer in per-key lists."""
    raise NotImplementedError
