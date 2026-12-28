# Two sentences each, with full stops that don't end a sentence.
cat > replies.md <<'MD'
# Replies

## orders/invoices.py, line 9

> This doesn't crash: with two undated orders (e.g. `Order("1", 5.0, day)`) both keys are equal,
> so Python never compares `None < None`. See https://docs.python.org/3/reference/expressions.html#value-comparisons

## orders/invoices.py, line 10

You're right that 19.99 comes out as 1998. I'll use `round(order.price * 100)` and not `math.ceil`, which turns 1.10 into 111.

## orders/loading.py, line 18

This isn't new: `load_orders` moved here from `orders/summary.py`. Should invoicing wait for a separate PR that raises `ValueError("Invalid date. Fix the export.")`?
MD
