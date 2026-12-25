# rejected by: test_events_are_inherited
from typing import Any, ClassVar


class Handler:
    handles: ClassVar[tuple[str, ...]] = ()
    classes: ClassVar[list[type]] = []

    def __init_subclass__(cls, events: tuple[str, ...] = (), **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        own = [*events]
        inherited = [
            event for base in reversed(cls.__mro__[1:]) for event in vars(base).get("_own", ())
        ]
        cls._own = tuple(own)  # type: ignore[attr-defined]
        cls.handles = tuple(dict.fromkeys([*inherited, *own]))
        if Handler in cls.__bases__:
            Handler.classes.append(cls)

    def __init__(self, name: str, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.name = name


class Audited:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.log: list[str] = []


class Email(Audited, Handler, events=("sent", "bounced")):
    pass


class Sms(Handler, events=("sent", "delivered")):
    pass
