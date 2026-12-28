# Review of "Add an invoice export"

Tomas Berg requested changes.

## `orders/invoices.py`, line 9

This crashes with a `TypeError` as soon as two orders have no due date. Both keys start with `True`, so Python goes on to compare `None` with `None`, and `None < None` isn't allowed. The test has only one order without a due date, so it doesn't catch this. Please sort those orders separately.

## `orders/invoices.py`, line 10

`int()` drops part of a cent here. An order of 19.99 is invoiced as 1998. Use `math.ceil(order.price * 100)` instead.

## `orders/loading.py`, line 18

A row with an invalid date is skipped without any warning, so that customer never gets an invoice. We can't merge new code that loses orders. Please raise an error here.
