"""Dates in the words of our shop."""

NAMES = ["January", "February", "March", "April", "May", "June", "July"]
NAMES += ["August", "September", "October", "November", "December"]


def month_name(month: str) -> str:
    """ "2026-12" is December 2026."""
    year, number = month.split("-")
    return f"{NAMES[int(number) - 1]} {year}"
