"""What was bought."""

from dataclasses import dataclass


@dataclass
class Order:
    customer: "Customer"
    month: str
    cents: int


from shop.customers import Customer  # noqa: E402  Customer needs Order, so this comes last


def example_orders() -> list[Order]:
    ada, bob = Customer("Ada"), Customer("Bob")
    return [ada.buy("2026-11", 500), ada.buy("2026-12", 1250), bob.buy("2026-12", 250)]
