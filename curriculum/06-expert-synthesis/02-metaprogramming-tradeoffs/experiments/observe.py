from collections.abc import Callable


def main() -> None:
    functions: dict[str, Callable[[], int]] = {}

    def register(function: Callable[[], int]) -> Callable[[], int]:
        functions[function.__name__] = function
        return function

    @register
    def answer() -> int:
        return 42

    assert functions["answer"] is answer

    class Base:
        subclasses: list[str] = []

        def __init_subclass__(cls) -> None:
            super().__init_subclass__()
            if "run" not in cls.__dict__:
                raise TypeError("run is required")
            Base.subclasses.append(cls.__name__)

    class Valid(Base):
        def run(self) -> int:
            return answer()

    assert Valid().run() == 42
    assert Base.subclasses == ["Valid"]
