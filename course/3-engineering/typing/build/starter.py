"""An event bus whose handlers must fit their events.

Write the code and the annotations. A strict type checker must accept every correct use and
reject every wrong one, such as a handler for UserDeleted that is subscribed to UserCreated. Do
not use Any, cast() or "# type: ignore".

EventBus()

    subscribe(kind, handler)
        From now on, call handler(event) for every published event that is an instance of kind,
        which includes subclasses. Handlers run in the order of their subscription. Returns a
        function without arguments that ends this subscription. Calling it again does nothing.
        The same handler can be subscribed several times, and each subscription ends on its own.

    on(kind)
        The same as a decorator, for handlers that stay forever. The decorated function can still
        be called with an event.

    publish(event)
        Call all handlers for this event and return how many there were. Handlers may subscribe
        and unsubscribe while this runs; that takes effect with the next event. If a handler
        raises, the error reaches the caller.

What the type checker must know:
- The parameter of a handler fits if it accepts every event of that kind. So a handler for a base
  class, or for object, is fine for a subclass. The other way round is an error.
- "lambda event: event.name" needs no annotation. Its event has the type kind.
- Handlers return nothing. A handler with a second parameter is an error.
"""


class EventBus:
    def subscribe(self, kind, handler):
        raise NotImplementedError

    def on(self, kind):
        raise NotImplementedError

    def publish(self, event):
        raise NotImplementedError
