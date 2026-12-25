"""Claims a name that belongs to another package as well."""

from streamforge import Event


class Plugin:
    name = "redact"

    def transform(self, event: Event) -> Event:
        return event


plugin = Plugin()
