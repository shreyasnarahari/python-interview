import traceback


def main() -> None:
    try:
        int("bad")
    except ValueError as error:
        rendered = "".join(traceback.format_exception(error))
        assert "ValueError" in rendered
        assert "bad" in rendered
