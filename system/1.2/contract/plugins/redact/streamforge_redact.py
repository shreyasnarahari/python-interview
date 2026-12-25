"""A plugin from somebody else: it hides all digits in messages."""

from dataclasses import replace

from streamforge import Event


class Redact:
    name = "redact"

    def transform(self, event: Event) -> Event:
        hidden = "".join("#" if letter.isdigit() else letter for letter in event.message)
        return replace(event, message=hidden)


plugin = Redact()
