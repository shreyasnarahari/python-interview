import json

from streamlog.models import Event, EventDecodeError, Level


def parse_event(line: str, line_number: int) -> Event:
    try:
        payload = json.loads(line)
    except json.JSONDecodeError as error:
        raise EventDecodeError(line_number, "invalid JSON") from error
    if not isinstance(payload, dict):
        raise EventDecodeError(line_number, "event must be an object")
    if "level" not in payload or "message" not in payload:
        raise EventDecodeError(line_number, "event requires level and message")
    raw_level = payload["level"]
    message = payload["message"]
    if not isinstance(raw_level, str) or not isinstance(message, str):
        raise EventDecodeError(line_number, "level and message must be strings")
    try:
        level = Level(raw_level.upper())
    except ValueError as error:
        raise EventDecodeError(line_number, "unknown level") from error
    return Event(level=level, message=message)
