"""Reference for events-for-subclasses.

"cls.handles += ..." reads the list of Handler and changes it in place. All classes shared one list.
A new tuple for each class cannot be shared by accident.

Audited did not call super().__init__(), so Handler.__init__() never ran: in the MRO of Email,
Audited comes first. A class that is meant to be combined has to pass on what it does not use. The
same holds for __init_subclass__(), which gets the keywords of the class statement.
"""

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
