import warnings
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class User:
    user_id: int
    display_name: str
    active: bool = True

    def __post_init__(self) -> None:
        if type(self.user_id) is not int:
            raise TypeError("user_id must be an integer")
        if self.user_id <= 0:
            raise ValueError("user_id must be positive")
        if not isinstance(self.display_name, str):
            raise TypeError("display_name must be a string")
        normalized_name = self.display_name.strip()
        if not normalized_name:
            raise ValueError("display_name must not be blank")
        if not isinstance(self.active, bool):
            raise TypeError("active must be a bool")
        object.__setattr__(self, "display_name", normalized_name)


def make_user(record: str, active: int = 1) -> User:
    warnings.warn(
        "make_user() is deprecated; construct "
        "User(user_id=..., display_name=..., active=...) instead",
        DeprecationWarning,
        stacklevel=2,
    )
    if not isinstance(record, str):
        raise TypeError("record must be a string")
    if type(active) is not int:
        raise TypeError("legacy active flag must be an integer")
    if active not in (0, 1):
        raise ValueError("legacy active flag must be 0 or 1")
    user_id_text, separator, display_name = record.partition(":")
    if not separator:
        raise ValueError("legacy record must have the form 'id:display_name'")
    if not user_id_text.isascii() or not user_id_text.isdecimal():
        raise ValueError("legacy user ID must contain only ASCII decimal digits")
    return User(int(user_id_text), display_name, active=bool(active))
