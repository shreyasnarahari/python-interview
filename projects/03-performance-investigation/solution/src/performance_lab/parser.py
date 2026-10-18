from collections.abc import Iterable


class ParseError(ValueError):
    def __init__(self, line_number: int, reason: str) -> None:
        self.line_number = line_number
        self.reason = reason
        super().__init__(f"line {line_number}: {reason}")


def _parse_line(line: str, line_number: int) -> tuple[str, int]:
    text = line.removesuffix("\n").removesuffix("\r")
    if "\n" in text or "\r" in text:
        raise ParseError(line_number, "unexpected line break")
    key, separator, raw_value = text.partition("=")
    if not separator or "=" in raw_value:
        raise ParseError(line_number, "expected exactly one '='")
    if not key.isascii() or not key.isidentifier():
        raise ParseError(line_number, "expected an ASCII identifier key")
    digits = raw_value[1:] if raw_value.startswith("-") else raw_value
    if not digits or not digits.isascii() or not digits.isdigit():
        raise ParseError(line_number, "expected a base-10 integer")
    try:
        value = int(raw_value)
    except ValueError:
        raise ParseError(line_number, "integer exceeds the interpreter limit") from None
    return key, value


def parse_slow(lines: Iterable[str]) -> dict[str, int]:
    values: dict[str, list[int]] = {}
    for line_number, line in enumerate(lines, start=1):
        key, value = _parse_line(line, line_number)
        values.setdefault(key, []).append(value)
    return {key: sum(items) for key, items in values.items()}


def parse_fast(lines: Iterable[str]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for line_number, line in enumerate(lines, start=1):
        key, value = _parse_line(line, line_number)
        totals[key] = totals.get(key, 0) + value
    return totals
