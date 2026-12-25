"""Statements that put the rows into a database."""

import sqlite3


def render(rows: list[tuple[str, int]]) -> str:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE report (name TEXT, amount INTEGER)")
    connection.executemany("INSERT INTO report VALUES (?, ?)", rows)
    connection.commit()
    try:
        return "\n".join(line for line in connection.iterdump() if line.startswith("INSERT"))
    finally:
        connection.close()
