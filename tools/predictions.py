"""Read prediction questions and run their code."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from course_layout import for_this_version

KEYS = {"id", "code", "answer", "explain"}
OPTIONAL = {"unit"}  # in a stage diagnostic: the unit that teaches the answer


class QuestionError(ValueError):
    """A predict.toml file does not follow the format."""


@dataclass(frozen=True, slots=True)
class Question:
    id: str
    code: str
    answer: str
    explain: str
    unit: str | None = None


def load_questions(path: Path) -> list[Question]:
    questions: list[Question] = []
    for entry in tomllib.loads(path.read_text(encoding="utf-8")).get("question", []):
        name = f"{path.name}: {entry.get('id', '(question without an id)')}"
        if entry.keys() - OPTIONAL != KEYS:
            raise QuestionError(f"{name}: needs exactly {', '.join(sorted(KEYS))}")
        answer = entry["answer"]
        if isinstance(answer, dict):
            try:
                answer = for_this_version(answer)
            except KeyError as error:
                raise QuestionError(f"{name}: no answer for Python {error.args[0]}") from None
        if not isinstance(answer, str) or not answer.strip() or "\n" in answer.strip():
            raise QuestionError(f"{name}: the answer must be one line of text")
        code = entry["code"].strip("\n") + "\n"
        explain = entry["explain"].strip()
        questions.append(Question(entry["id"], code, answer.strip(), explain, entry.get("unit")))
    ids = [question.id for question in questions]
    if len(set(ids)) != len(ids):
        raise QuestionError(f"{path.name}: two questions have the same id")
    return questions


def run(code: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=15, check=False
    )
    if result.returncode:
        raise QuestionError(f"the code failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def same(left: str, right: str) -> bool:
    """Compare two answers without looking at spaces."""
    return "".join(left.split()) == "".join(right.split())
