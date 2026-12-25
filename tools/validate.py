"""Run every repository quality gate. Independent checks run at the same time."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "Course structure and links": ["tools/check_curriculum.py"],
    "Verified documentation examples": ["tools/check_examples.py"],
    "Version-specific claims": ["tools/check_claims.py"],
    "Prediction questions": ["tools/check_predictions.py"],
    "Strict static typing": ["tools/check_typing.py"],
    "Contracts": ["tools/check_labs.py"],
    "Lint": ["-m", "ruff", "check", "."],
    "Tools": ["-m", "pytest", "-q", "tests"],
    "Releases and their clients": ["tools/check_system.py"],
}


def run(command: list[str]) -> tuple[int, str, float]:
    start = time.perf_counter()
    result = subprocess.run(
        [sys.executable, *command],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout.strip(), time.perf_counter() - start


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-packaging", action="store_true")
    args = parser.parse_args()
    checks = dict(CHECKS)
    if args.skip_packaging:
        del checks["Releases and their clients"]
    failed: list[str] = []
    with ThreadPoolExecutor(len(checks)) as pool:
        jobs = {pool.submit(run, command): label for label, command in checks.items()}
        for job in as_completed(jobs):
            code, output, seconds = job.result()
            print(f"\n==> {jobs[job]}: {'FAILED' if code else 'ok'} in {seconds:.0f} s", flush=True)
            whole = code or "Releases" in jobs[job]
            print(output if whole else output.splitlines()[-1], flush=True)
            if code:
                failed.append(jobs[job])
    if failed:
        print(f"\nFailed: {', '.join(failed)}", file=sys.stderr)
        return 1
    print("\nAll curriculum validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
