"""What was bought."""

from __future__ import annotations

from dataclasses import dataclass

try:
    from shop.customers import Customer
except ImportError:
    pass


@dataclass
class Order:
    customer: Customer
    month: str
    cents: int
