from itertools import groupby


def main() -> None:
    values = [1, 1, 2, 1]
    groups = [(key, len(list(group))) for key, group in groupby(values)]
    assert groups == [(1, 2), (2, 1), (1, 1)]
