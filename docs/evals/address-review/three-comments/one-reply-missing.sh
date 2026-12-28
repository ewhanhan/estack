# Leaves the last heading empty.
cat > replies.md <<'MD'
## `orders/invoices.py`, line 9

Two orders without a due date don't crash here.

## `orders/invoices.py`, line 10

I'll use `round`, because `math.ceil` turns 1.10 into 111.

## `orders/loading.py`, line 18
MD
