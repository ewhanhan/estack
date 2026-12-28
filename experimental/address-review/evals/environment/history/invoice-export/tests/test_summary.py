from datetime import date
from pathlib import Path

from orders.loading import load_orders
from orders.models import Order
from orders.summary import orders_per_month


def test_loads_the_export(tmp_path: Path) -> None:
    path = tmp_path / "orders.csv"
    path.write_text("number,price,placed,due\n1001,12.50,2026-03-02,2026-04-01\n1002,8.00,2026-03-09,\n")
    assert load_orders(path) == [
        Order("1001", 12.5, date(2026, 3, 2), date(2026, 4, 1)),
        Order("1002", 8.0, date(2026, 3, 9)),
    ]


def test_counts_orders_per_month() -> None:
    placed = [date(2026, 4, 1), date(2026, 3, 2), date(2026, 3, 9)]
    orders = [Order(str(number), 5.0, day) for number, day in enumerate(placed)]
    assert orders_per_month(orders) == {"2026-03": 2, "2026-04": 1}
