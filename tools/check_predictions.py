"""Run the code of every prediction question and compare its output with the stated answer."""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from course_layout import ROOT, version_key
from predictions import Question, QuestionError, load_questions, run


def answer_error(question: Question) -> str | None:
    try:
        output = run(question.code)
    except (QuestionError, subprocess.TimeoutExpired) as error:
        return f"{question.id}: {error}"
    if output != question.answer:
        return f"{question.id}: states {question.answer!r}, but the code prints {output!r}"
    return None


def check(root: Path) -> tuple[int, list[str]]:
    files = sorted((root / "course").glob("*/*/predict.toml"))
    files += sorted((root / "assessment").glob("diagnostics/*/questions.toml"))
    count = 0
    errors: list[str] = []
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for path in files:
            name = path.relative_to(root).as_posix()
            try:
                questions = load_questions(path)
            except QuestionError as error:
                errors.append(f"{name}: {error}")
                continue
            count += len(questions)
            found = pool.map(answer_error, questions)
            errors += [f"{name}: {error}" for error in found if error is not None]
    return count, errors


def main() -> int:
    count, errors = check(ROOT)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {count} prediction questions on Python {version_key()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
