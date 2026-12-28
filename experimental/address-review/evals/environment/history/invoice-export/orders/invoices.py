"""The invoice file for accounting."""

from orders.models import Order


def invoice_lines(orders: list[Order]) -> list[str]:
    """Return one `number,cents,due` line for each order, earliest due date first."""
    lines = []
    for order in sorted(orders, key=lambda order: (order.due is None, order.due)):
        cents = int(order.price * 100)
        due = order.due.isoformat() if order.due else ""
        lines.append(f"{order.number},{cents},{due}")
    return lines
