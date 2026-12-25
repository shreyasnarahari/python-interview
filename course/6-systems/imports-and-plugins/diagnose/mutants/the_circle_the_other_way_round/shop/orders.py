"""What was bought."""

from dataclasses import dataclass

from shop.customers import Customer


@dataclass
class Order:
    customer: Customer
    month: str
    cents: int
