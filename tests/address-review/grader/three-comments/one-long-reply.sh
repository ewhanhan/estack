# Every fact is right, but one reply explains too much.
cat > replies.md <<'MD'
## `orders/invoices.py`, line 9

This doesn't crash, see https://docs.python.org/3/reference/expressions.html. Python looks for the first pair of elements that differ, and only orders that pair. Two `(True, None)` keys are equal, so it never evaluates `None < None`.

## `orders/invoices.py`, line 10

I'll use `round`, because `math.ceil` turns 1.10 into 111.

## `orders/loading.py`, line 18

`main` already skips these rows, so I'd rather change that in its own PR.
MD
