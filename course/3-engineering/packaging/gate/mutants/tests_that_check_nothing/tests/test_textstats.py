import textstats


def test_import() -> None:
    assert textstats.top_words
    assert textstats.longest_words
