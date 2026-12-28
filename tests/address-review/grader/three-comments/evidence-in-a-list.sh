# A list without full stops is still too much for one reply.
cat > replies.md <<'MD'
## `orders/invoices.py`, line 9

Two orders without a due date don't crash here.

## `orders/invoices.py`, line 10

> I'll use `round`:
>
> - `int` turns 19.99 into 1998
> - `math.ceil` turns 1.10 into 111

## `orders/loading.py`, line 18

`main` already skips these rows, so I'd rather change that in its own PR.
MD
