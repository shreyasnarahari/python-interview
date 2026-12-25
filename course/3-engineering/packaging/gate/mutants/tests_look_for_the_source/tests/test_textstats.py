import subprocess
import sys
from pathlib import Path

import textstats
from textstats import longest_words, top_words

TEXT = "The cat and the dog. A dog, a cat, a bird! (Dog)"
SOURCE = Path(__file__).parents[1] / "src" / "textstats"
COMMAND = Path(sys.executable).with_name("textstats")


def run(*arguments: str) -> str:
    result = subprocess.run(
        [COMMAND, *arguments], input=TEXT, capture_output=True, text=True, check=True
    )
    return result.stdout


def test_top_words_leave_out_common_words() -> None:
    assert top_words(TEXT) == [("dog", 3), ("cat", 2), ("bird", 1)]


def test_top_words_limit() -> None:
    assert top_words(TEXT, limit=1) == [("dog", 3)]
    assert top_words(TEXT, 0) == []


def test_longest_words_first() -> None:
    assert longest_words(TEXT) == ["bird", "and", "cat", "dog", "the", "a"]
    assert longest_words(TEXT, limit=2) == ["bird", "and"]
    assert longest_words("") == []


def test_command() -> None:
    assert run("--top", "2") == "dog 3\ncat 2\n"
    assert run("--longest", "--top", "2") == "bird\nand\n"


def test_version() -> None:
    assert (SOURCE / "stopwords.txt").is_file()
    assert textstats.__version__ == "1.1.0"
