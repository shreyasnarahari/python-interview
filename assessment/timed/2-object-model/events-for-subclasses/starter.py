"""Time: 20 minutes.

Symptom: an Email handler suddenly receives events that only Sms has asked for. And since somebody
has added the class Audited, Email("ada").name raises AttributeError.

Subclasses of Handler name their events in the class statement: class Email(Handler,
events=("sent",)). What must hold:

- handles is a tuple with the events of the class itself and of the classes that it inherits from,
  each only once: first those of its parents, in the order of the MRO from the far end, then its
  own;
- a class does not see the events of its brothers and sisters, or of its children;
- Handler.classes lists all subclasses in the order in which they were defined, also the indirect
  ones;
- a subclass can be combined with other classes that have their own __init__ or
  __init_subclass__, in any order. All of them run.
"""

from typing import Any, ClassVar


class Handler:
    handles: ClassVar[Any] = []
    classes: ClassVar[list[type]] = []

    def __init_subclass__(cls, events: tuple[str, ...] = ()) -> None:
        cls.handles += list(events)
        Handler.classes.append(cls)

    def __init__(self, name: str) -> None:
        self.name = name


class Audited:
    """Can be combined with any handler."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.log: list[str] = []


class Email(Audited, Handler, events=("sent", "bounced")):
    pass


class Sms(Handler, events=("sent", "delivered")):
    pass
