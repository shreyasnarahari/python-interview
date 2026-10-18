import warnings
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class User:
    user_id: int
    display_name: str
    active: bool = True

    def __post_init__(self) -> None:
        """Validate and normalize the modern value object."""
        raise NotImplementedError


def make_user(record: str, active: int = 1) -> User:
    """Warn, validate the legacy record and 0/1 flag, and delegate to User."""
    warnings.warn(
        "make_user() is deprecated; construct User directly",
        DeprecationWarning,
        stacklevel=2,
    )
    raise NotImplementedError
