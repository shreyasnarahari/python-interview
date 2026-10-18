from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = sorted((ROOT / "curriculum").glob("*/*/experiments/*.py"))


@pytest.mark.parametrize("path", EXPERIMENTS, ids=lambda path: path.parent.parent.name)
def test_experiment(path: Path) -> None:
    from tests.helpers import load_module

    module = load_module(path)
    main = getattr(module, "main", None)
    assert callable(main), f"{path} must define main()"
    main()
