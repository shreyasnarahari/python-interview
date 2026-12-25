"""A plugin for streamforge 2.0 that takes the drama out of everything."""

from streamforge import Event, Level


class Calm:
    name = "calm"

    def transform(self, event: Event) -> Event:
        return Event(Level.DEBUG, event.message.lower())


plugin = Calm()
