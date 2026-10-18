"""Validate curriculum structure and learning-path reachability."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = {
    "01-language-semantics": [
        "01-names-objects-mutability",
        "02-control-flow-pattern-matching",
        "03-functions-scope-annotations",
        "04-data-structures-equality-hashing",
    ],
    "02-pythonic-design": [
        "01-iterators-generators-streaming",
        "02-exceptions-context-managers",
        "03-data-model-oop-descriptors",
        "04-protocols-generics-dataclasses",
        "05-standard-library-by-problem",
    ],
    "03-engineering": [
        "01-testing-debugging",
        "02-logging-observability",
        "03-advanced-static-typing",
        "04-packaging-dependencies-ci",
    ],
    "04-concurrency-and-async": [
        "01-threading-and-synchronization",
        "02-processes-ipc-and-gil",
        "03-asyncio-task-lifetimes",
        "04-cancellation-backpressure-context",
        "05-free-threaded-experiments",
    ],
    "05-cpython-and-performance": [
        "01-bytecode-and-frames",
        "02-reference-counting-and-cyclic-gc",
        "03-memory-and-buffer-protocol",
        "04-profiling-and-benchmarking",
        "05-native-optimization-options",
    ],
    "06-expert-synthesis": [
        "01-import-system-and-plugins",
        "02-metaprogramming-tradeoffs",
        "03-contextvars-and-diagnostics",
        "04-compatibility-and-migration",
    ],
}
REQUIRED_FILES = [
    "README.md",
    "lesson.md",
    "references.md",
    "lab/starter.py",
    "lab/test_lab.py",
    "solution/solution.py",
    "solution/test_solution.py",
]


def main() -> int:
    errors: list[str] = []
    learning_path = ROOT / "docs" / "learning-path.md"
    path_text = learning_path.read_text(encoding="utf-8") if learning_path.exists() else ""
    count = 0
    for stage, modules in MODULES.items():
        for name in modules:
            module = ROOT / "curriculum" / stage / name
            relative = module.relative_to(ROOT).as_posix()
            count += 1
            for filename in REQUIRED_FILES:
                if not (module / filename).is_file():
                    errors.append(f"{relative}: missing {filename}")
            if not list((module / "experiments").glob("*.py")):
                errors.append(f"{relative}: missing executable experiment")
            readme = module / "README.md"
            if readme.is_file():
                text = readme.read_text(encoding="utf-8")
                for heading in ("## Prerequisites", "## Outcomes", "## Mastery gate"):
                    if heading not in text:
                        errors.append(f"{relative}/README.md: missing '{heading}'")
            if relative not in path_text:
                errors.append(f"docs/learning-path.md: {relative} is not linked")
    print(f"Checked {count} curriculum modules.")
    if errors:
        print("\n".join(errors))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
