import re

_last: dict[str, str | None] = {}
_DURATION = re.compile(r"(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?")


def parse_duration(text: str) -> int:
    match = _DURATION.fullmatch(text.strip())
    if match is None or not match[0]:
        raise ValueError(f"not a duration: {text!r}")
    parts = {key: value for key, value in zip("hms", match.groups(), strict=True) if value}
    _last.update(parts)
    hours, minutes, seconds = (int(_last.get(key) or 0) for key in "hms")
    return hours * 3600 + minutes * 60 + seconds
