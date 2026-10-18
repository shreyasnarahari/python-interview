from collections.abc import Callable


def instruction_names(function: Callable[..., object]) -> tuple[str, ...]:
    """Return disassembly opnames in emitted order without asserting a fixed opcode sequence."""
    raise NotImplementedError
