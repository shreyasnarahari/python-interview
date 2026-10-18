import dis
from collections.abc import Callable


def instruction_names(function: Callable[..., object]) -> tuple[str, ...]:
    return tuple(instruction.opname for instruction in dis.get_instructions(function))
