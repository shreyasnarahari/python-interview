import dis


def add(left: int, right: int) -> int:
    return left + right


def main() -> None:
    instructions = tuple(dis.get_instructions(add))
    assert instructions[-1].opname == "RETURN_VALUE"
    assert add.__code__.co_varnames[:2] == ("left", "right")
