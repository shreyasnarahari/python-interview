"""What was bought."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shop.customers import Customer


@dataclass
class Order:
    customer: Customer
    month: str
    cents: int
