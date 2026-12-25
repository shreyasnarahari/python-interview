# rejected by: test_handlers_get_their_events_in_order
from collections.abc import Callable


class EventBus:
    def __init__(self) -> None:
        # Each entry returns whether the event was one of its own.
        self._deliveries: list[Callable[[object], bool]] = []

    def subscribe[E](self, kind: type[E], handler: Callable[[E], None]) -> Callable[[], None]:
        def deliver(event: object) -> bool:
            if type(event) is not kind or not isinstance(event, kind):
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
