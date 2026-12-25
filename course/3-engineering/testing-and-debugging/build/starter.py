"""Write the tests. The code exists already, in many versions, and only one of them is right.

parse_duration(text) turns a text such as "1h30m" into a number of seconds. Its specification:

- A duration has hours (h), minutes (m) and seconds (s): "1h30m" is 5400, "2m" is 120, and
  "1h1m1s" is 3661. Each part is optional, but there must be at least one.
- The parts come in this order, and each at most once.
- A number has one or more of the digits 0 to 9, with no upper limit: "90m" is 5400. It has no
  sign, no fraction and no other kind of digit. "0s" is 0.
- Spaces around the text are ignored. Spaces inside are not allowed.
- The units are lower-case letters.
- Everything else raises ValueError.
- The result depends only on the text.

Write pytest tests in this file. They get the function under test as the fixture parse_duration.
You can use everything that pytest and Hypothesis offer.

The contract runs your tests against the right version, where all of them must pass, and against
15 faulty ones, where at least one must fail each time. The faulty versions are in the folder
"implementations". Try to find them all before you look: in real life, nobody shows you the bug.
"""

from collections.abc import Callable

type Parse = Callable[[str], int]


def test_minutes(parse_duration: Parse) -> None:
    raise NotImplementedError("replace this with tests of your own")
