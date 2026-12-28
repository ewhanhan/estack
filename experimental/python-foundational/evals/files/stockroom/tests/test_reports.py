from stockroom.items import Item
from stockroom.reports import low_stock


def test_low_stock_lists_the_lowest_quantity_first() -> None:
    items = [Item("bolt", 4), Item("nut", 9), Item("washer", 1)]
    assert low_stock(items, minimum=5) == ["washer", "bolt"]


def test_low_stock_leaves_out_items_at_the_minimum() -> None:
    assert low_stock([Item("bolt", 5)], minimum=5) == []
