from datetime import date

from orders.invoices import invoice_lines
from orders.models import Order

PLACED = date(2026, 3, 2)


def test_writes_the_earliest_due_date_first() -> None:
    orders = [
        Order("1001", 12.5, PLACED),
        Order("1002", 8.0, PLACED, date(2026, 5, 1)),
        Order("1003", 20.0, PLACED, date(2026, 4, 1)),
    ]
    assert invoice_lines(orders) == ["1003,2000,2026-04-01", "1002,800,2026-05-01", "1001,1250,"]
