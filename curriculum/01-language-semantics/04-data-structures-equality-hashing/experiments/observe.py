def main() -> None:
    values = ["first", "second", "first"]
    assert list(dict.fromkeys(values)) == ["first", "second"]
    assert hash(1) == hash(1.0)
    numeric_values = [1, 1.0]
    assert len(set(numeric_values)) == 1
