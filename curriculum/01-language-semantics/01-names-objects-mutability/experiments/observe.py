def main() -> None:
    original = [1]
    alias = original
    independent = original.copy()
    alias.append(2)
    assert original == [1, 2]
    assert independent == [1]
    assert alias is original
    assert independent is not original
