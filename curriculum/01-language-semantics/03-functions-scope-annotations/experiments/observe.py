def main() -> None:
    functions = []
    for value in range(3):
        def read(bound: int = value) -> int:
            return bound
        functions.append(read)
    assert [function() for function in functions] == [0, 1, 2]
