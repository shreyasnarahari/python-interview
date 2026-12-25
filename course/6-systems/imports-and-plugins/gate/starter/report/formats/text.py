"""Plain text."""


def render(rows: list[tuple[str, int]]) -> str:
    return "\n".join(f"{name}: {amount}" for name, amount in rows)
