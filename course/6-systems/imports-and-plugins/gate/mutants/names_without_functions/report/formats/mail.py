"""A message as a mail server wants to have it."""

import smtplib
from email.message import EmailMessage


def render(rows: list[tuple[str, int]]) -> str:
    message = EmailMessage()
    message["Subject"] = f"Report with {len(rows)} rows"
    message.set_content("\n".join(f"{name}: {amount}" for name, amount in rows))
    return smtplib.quotedata(message.as_string().strip())
