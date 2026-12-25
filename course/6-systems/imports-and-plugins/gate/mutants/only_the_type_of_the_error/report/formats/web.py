"""The answer of a web server."""

import html
from http.server import BaseHTTPRequestHandler


def render(rows: list[tuple[str, int]]) -> str:
    cells = "".join(f"<li>{html.escape(name)}: {amount}</li>" for name, amount in rows)
    status, _ = BaseHTTPRequestHandler.responses[200]
    return f"HTTP/1.1 200 {status}\n\n<ul>{cells}</ul>"
