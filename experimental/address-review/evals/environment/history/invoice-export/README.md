# orders

Small reports from the shop's order export.

- `orders/summary.py` counts orders per month.
- `orders/invoices.py` writes the invoice file for accounting. The earliest due
  date comes first, and orders without one come last.
- `orders/refunds.py` writes the refund file for the payment provider.

Prices are in euros, with two decimals. Accounting and the payment provider take
whole cents.

Run the tests with `python -m pytest`.
