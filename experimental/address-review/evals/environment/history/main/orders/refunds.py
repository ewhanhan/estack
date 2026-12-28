"""The refund file for the payment provider."""

from orders.models import Refund


def refund_lines(refunds: list[Refund]) -> list[str]:
    """Return one `order,cents` line for each refund."""
    return [f"{refund.order},{int(refund.amount * 100)}" for refund in refunds]
