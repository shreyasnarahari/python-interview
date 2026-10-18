import tomllib
from pathlib import Path


def read_project_name(path: Path) -> str:
    with path.open("rb") as stream:
        metadata = tomllib.load(stream)
    project = metadata.get("project")
    if not isinstance(project, dict):
        raise ValueError("missing project table")
    name = project.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("project.name must be a nonempty string")
    return name
