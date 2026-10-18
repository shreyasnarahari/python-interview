class Positive:
    """Reusable integer descriptor rejecting booleans, non-integers, and values <= 0."""

    def __set_name__(self, owner: type, name: str) -> None:
        self.storage_name = f"_{name}"

    def __get__(self, instance: object | None, owner: type) -> object:
        raise NotImplementedError

    def __set__(self, instance: object, value: int) -> None:
        raise NotImplementedError


class Inventory:
    count = Positive()
