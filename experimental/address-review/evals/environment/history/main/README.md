# orders

Small reports from the shop's order export.

- `orders/summary.py` counts orders per month.
- `orders/refunds.py` writes the refund file for the payment provider.

Prices are in euros, with two decimals. The payment provider takes whole cents.

Run the tests with `python -m pytest`.
