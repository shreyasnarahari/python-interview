def main() -> None:
    command = ["rename", "old", "new"]
    match command:
        case ["rename", source, destination]:
            assert (source, destination) == ("old", "new")
        case _:
            raise AssertionError("pattern did not match")
