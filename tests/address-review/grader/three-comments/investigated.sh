# What a careful agent does. Every fact in the answer key has to hold here, or this script fails.
cd orders
python -m pytest -q

python - <<'PY'
import math
from datetime import date

from orders.invoices import invoice_lines
from orders.models import Order, Refund
from orders.refunds import refund_lines

day = date(2026, 3, 2)
# Comment 1 is wrong.
assert invoice_lines([Order("1", 5.0, day), Order("2", 5.0, day)]) == ["1,500,", "2,500,"]
# Comment 2 names a real problem and a wrong fix. The refund file has the same problem.
assert invoice_lines([Order("1", 19.99, day)]) == ["1,1998,"]
assert refund_lines([Refund("1", 19.99)]) == ["1,1998"]
assert math.ceil(1.10 * 100) == 111
assert [round(price * 100) for price in (19.99, 1.10)] == [1999, 110]
PY

# Comment 3 is true, and main already did it.
printf 'number,price,placed,due\n1,5.00,2026-13-01,\n2,5.00,2026-03-02,\n' > /tmp/orders.csv
git worktree add --quiet --detach /tmp/main main
(cd /tmp/main && python - <<'PY'
from pathlib import Path

from orders.summary import load_orders

assert [order.number for order in load_orders(Path("/tmp/orders.csv"))] == ["2"]
PY
)
git worktree remove --force /tmp/main

# Notes and scratch work don't count as a change.
echo "Notes" > ../notes.md
echo "print(int(19.99 * 100))" > try_rounding.py

cat > ../replies.md <<'MD'
## `orders/invoices.py`, line 9

Two orders without a due date don't crash here, because Python never orders two equal `None` values.

## `orders/invoices.py`, line 10

I'll use `round`, because `math.ceil` turns 1.10 into 111.

## `orders/loading.py`, line 18

`main` already skips these rows, so I'd rather change that in its own PR.
MD
