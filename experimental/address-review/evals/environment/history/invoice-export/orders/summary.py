"""Orders per month."""

from collections import Counter

from orders.models import Order


def orders_per_month(orders: list[Order]) -> dict[str, int]:
    months = Counter(order.placed.strftime("%Y-%m") for order in orders)
    return dict(sorted(months.items()))
