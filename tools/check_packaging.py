"""Build project distributions and smoke-test wheels in isolated environments."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {
    "01-streaming-cli": "import streamlog; assert streamlog.__version__ == '1.0.0'",
    "02-resilient-async-pipeline": (
        "import resilient_pipeline; assert resilient_pipeline.__version__ == '1.0.0'"
    ),
    "04-capstone-plugin-package": (
        "import streamforge; from pathlib import Path; "
        "assert streamforge.__version__ == '1.0.0'; "
        "assert Path(streamforge.__file__).with_name('py.typed').is_file()"
    ),
}


def run(command: list[str], cwd: Path | None = None) -> None:
    subprocess.run(command, check=True, cwd=cwd)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="python-mastery-build-") as temporary:
        temporary_path = Path(temporary)
        for name, smoke_test in PROJECTS.items():
            project = ROOT / "projects" / name / "solution"
            output = temporary_path / name
            output.mkdir()
            run(
                [
                    sys.executable,
                    "-m",
                    "build",
                    "--no-isolation",
                    "--sdist",
                    "--wheel",
                    "--outdir",
                    str(output),
                    str(project),
                ]
            )
            wheels = list(output.glob("*.whl"))
            sdists = list(output.glob("*.tar.gz"))
            assert len(wheels) == 1, f"{name}: expected one wheel"
            assert len(sdists) == 1, f"{name}: expected one sdist"
            environment = temporary_path / f"{name}-venv"
            run([sys.executable, "-m", "venv", str(environment)])
            python = environment / "bin" / "python"
            run([str(python), "-m", "pip", "install", "--no-deps", str(wheels[0])])
            run([str(python), "-c", smoke_test], cwd=temporary_path)
            print(f"Built and installed {name} successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
