class Named:
    def __set_name__(self, owner: type, name: str) -> None:
        self.public_name = name


class Example:
    field = Named()


def main() -> None:
    assert Example.field.public_name == "field"
    assert Example.__mro__[-1] is object
