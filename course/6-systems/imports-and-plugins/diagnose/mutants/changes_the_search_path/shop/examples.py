"""Some orders to try the reports with."""

from shop.customers import Customer
from shop.orders import Order


def example_orders() -> list[Order]:
    ada, bob = Customer("Ada"), Customer("Bob")
    return [ada.buy("2026-11", 500), ada.buy("2026-12", 1250), bob.buy("2026-12", 250)]
