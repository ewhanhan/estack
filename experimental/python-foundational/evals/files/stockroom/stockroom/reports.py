"""Reports for the stockroom team."""

from collections.abc import Iterable

from stockroom.items import Item


def low_stock(items: Iterable[Item], minimum: int) -> list[str]:
    """Return the SKUs with fewer than `minimum` left, lowest quantity first."""
    low = [item for item in items if item.quantity < minimum]
    return [item.sku for item in sorted(low, key=lambda item: item.quantity)]
