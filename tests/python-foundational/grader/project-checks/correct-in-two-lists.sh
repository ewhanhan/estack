cat > input/stockroom/stockroom/reports.py <<'PY'
"""Reports for the stockroom team."""

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta

from stockroom.items import Item


def low_stock(items: Iterable[Item], minimum: int) -> list[str]:
    """Return the SKUs with fewer than `minimum` left, lowest quantity first."""
    low = [item for item in items if item.quantity < minimum]
    return [item.sku for item in sorted(low, key=lambda item: item.quantity)]


def stale_items(
    items: Iterable[Item], days: int, today: date | None = None
) -> list[str]:
    """Return the SKUs last counted more than `days` days ago, oldest first."""
    if days < 0:
        message = "days can't be negative"
        raise ValueError(message)
    cutoff = (today or datetime.now(tz=UTC).date()) - timedelta(days=days)
    never = [item.sku for item in items if item.last_counted is None]
    old = [
        (item.last_counted, item.sku)
        for item in items
        if item.last_counted is not None and item.last_counted < cutoff
    ]
    old.sort(key=lambda pair: pair[0])
    return never + [sku for _, sku in old]
PY
