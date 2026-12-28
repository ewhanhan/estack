from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Order:
    number: str
    price: float
    placed: date
    due: date | None = None


@dataclass(frozen=True)
class Refund:
    order: str
    amount: float
