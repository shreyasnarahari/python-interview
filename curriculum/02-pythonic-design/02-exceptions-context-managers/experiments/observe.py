def main() -> None:
    try:
        try:
            int("not-a-number")
        except ValueError as error:
            raise RuntimeError("invalid configuration") from error
    except RuntimeError as wrapped:
        assert isinstance(wrapped.__cause__, ValueError)
