"""The reports of the shop."""

from calendar import month_name
from email.utils import mktime_tz, parsedate_tz

from shop.app import register
from shop.orders import example_orders


@register
def total(month: str) -> str:
    cents = sum(order.cents for order in example_orders() if order.month == month)
    return f"{month_name(month)}: {cents / 100:.2f}"


@register
def newsletter(sent: str) -> str:
    """The date is the one in the header of an e-mail."""
    fields = parsedate_tz(sent)
    if fields is None:
        raise ValueError(f"{sent!r} is not a date")
    day = mktime_tz(fields) // 86_400
    return f"newsletter of {month_name(f'{fields[0]}-{fields[1]}')}, day {day}"
