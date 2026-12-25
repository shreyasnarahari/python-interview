"""A spreadsheet. This needs openpyxl, which not everybody has installed."""

import openpyxl


def render(rows: list[tuple[str, int]]) -> str:
    book = openpyxl.Workbook()
    for row in rows:
        book.active.append(row)
    return f"spreadsheet with {book.active.max_row} rows"
