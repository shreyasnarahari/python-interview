import ast
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

MAIL = "Fri, 25 Dec 2026 10:00:00 +0000"


@pytest.fixture
def project(subject_path: Path, tmp_path: Path) -> Path:
    ignored = shutil.ignore_patterns("__pycache__")
    return shutil.copytree(subject_path, tmp_path / "project", ignore=ignored)


def python(project: Path, *arguments: str) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, *arguments],
        cwd=project,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=15,
        check=False,
    )
    return result.returncode, result.stdout.strip()


def test_every_module_can_come_first(project: Path) -> None:
    modules = {path.stem for path in (project / "shop").glob("*.py")} - {"__init__", "__main__"}
    assert modules >= {"app", "customers", "orders", "reports"}
    for name in sorted(modules):
        assert python(project, "-c", f"import shop.{name}") == (0, ""), f"import shop.{name}"


def test_commands_are_known(project: Path) -> None:
    assert python(project, "-m", "shop.app", "commands") == (0, "newsletter total")
    assert python(project, "-m", "shop.app") == (0, "newsletter total")
    code, text = python(project, "-m", "shop.app", "refund")
    assert code == 2 and "newsletter total" in text


def test_total(project: Path) -> None:
    assert python(project, "-m", "shop.app", "total", "2026-12") == (0, "December 2026: 15.00")
    assert python(project, "-m", "shop.app", "total", "2026-11") == (0, "November 2026: 5.00")


def test_newsletter(project: Path) -> None:
    expected = "newsletter of December 2026, day 20812"
    assert python(project, "-m", "shop.app", "newsletter", MAIL) == (0, expected)
    assert python(project, "-c", "import calendar; calendar.TextCalendar") == (0, "")


@pytest.mark.keeps
def test_public_names(project: Path) -> None:
    code = """
from shop.orders import Order
from shop.customers import Customer
from shop.app import COMMANDS, main, register
from shop.reports import newsletter, total

order = Customer("Eve").buy("2026-01", 5)
assert isinstance(order, Order) and order.customer.orders == [order]
assert COMMANDS == {"newsletter": newsletter, "total": total}
assert register(len) is len and COMMANDS["len"] is len
"""
    assert python(project, "-c", code) == (0, "")


@pytest.mark.keeps
def test_no_tricks(project: Path) -> None:
    for path in project.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                name = f"{node.value.id}.{node.attr}"
                assert name not in {"sys.path", "sys.modules", "importlib.import_module"}
            if isinstance(node, ast.Name):
                assert node.id not in {"__import__", "exec", "eval"}
            assert not isinstance(node, ast.Try), f"{path.name} hides an error"
