from orders.models import Refund
from orders.refunds import refund_lines


def test_writes_refunds_in_cents() -> None:
    assert refund_lines([Refund("1001", 12.5), Refund("1002", 8.0)]) == ["1001,1250", "1002,800"]
