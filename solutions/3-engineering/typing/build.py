"""Reference for typing/build.

The bus holds handlers for many kinds of events in one list. A type such as
"dict from type[E] to handlers of E, for every E" does not exist. The usual way out is Any.

Here, each subscription is wrapped in a function that takes any object, asks isinstance(), and
calls the handler only then. In that branch, the checker knows that the event is an E. So the
type is checked where it is known, and forgotten only afterwards.
"""

from collections.abc import Callable


class EventBus:
    def __init__(self) -> None:
        # Each entry returns whether the event was one of its own.
        self._deliveries: list[Callable[[object], bool]] = []

    def subscribe[E](self, kind: type[E], handler: Callable[[E], None]) -> Callable[[], None]:
        def deliver(event: object) -> bool:
            if not isinstance(event, kind):
                return False
            handler(event)
            return True

        def unsubscribe() -> None:
            if deliver in self._deliveries:
                self._deliveries.remove(deliver)

        self._deliveries.append(deliver)
        return unsubscribe

    def on[E](self, kind: type[E]) -> Callable[[Callable[[E], None]], Callable[[E], None]]:
        def decorate(handler: Callable[[E], None]) -> Callable[[E], None]:
            self.subscribe(kind, handler)
            return handler

        return decorate

    def publish(self, event: object) -> int:
        return sum([deliver(event) for deliver in tuple(self._deliveries)])
