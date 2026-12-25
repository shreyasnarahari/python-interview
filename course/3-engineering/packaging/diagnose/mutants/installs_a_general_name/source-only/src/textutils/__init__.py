"""Helpers that started in one project and are now used in several places of it."""


def words(text: str) -> list[str]:
    return ["".join(filter(str.isalnum, word)) for word in text.lower().split()]
