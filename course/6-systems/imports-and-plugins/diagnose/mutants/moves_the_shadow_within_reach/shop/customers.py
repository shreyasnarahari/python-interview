"""Who buys."""

from dataclasses import dataclass, field

from shop.orders import Order


@dataclass
class Customer:
    name: str
    orders: list[Order] = field(default_factory=list)

    def buy(self, month: str, cents: int) -> Order:
        order = Order(self, month, cents)
        self.orders.append(order)
        return order
