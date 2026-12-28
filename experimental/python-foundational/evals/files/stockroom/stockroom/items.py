"""Items on the shelves."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Item:
    """One product and what the last count found."""

    sku: str
    quantity: int
    last_counted: date | None = None
