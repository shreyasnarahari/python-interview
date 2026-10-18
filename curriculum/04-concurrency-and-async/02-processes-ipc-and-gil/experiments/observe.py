import subprocess
import sys


def main() -> None:
    result = subprocess.run(
        [sys.executable, "-c", "print(sum(value * value for value in range(10)))"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert int(result.stdout.strip()) == 285
