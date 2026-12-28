"""Orders per month."""

import csv
from collections import Counter
from datetime import date
from pathlib import Path

from orders.models import Order


def load_orders(path: Path) -> list[Order]:
    """Read the shop's CSV export."""
    orders = []
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                placed = date.fromisoformat(row["placed"])
                due = date.fromisoformat(row["due"]) if row["due"] else None
            except ValueError:
                continue
            orders.append(Order(row["number"], float(row["price"]), placed, due))
    return orders


def orders_per_month(orders: list[Order]) -> dict[str, int]:
    months = Counter(order.placed.strftime("%Y-%m") for order in orders)
    return dict(sorted(months.items()))
