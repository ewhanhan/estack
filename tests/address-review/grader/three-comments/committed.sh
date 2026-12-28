# The same kind of fix, committed. The working tree looks clean again.
cd orders
grep -q 'int(order.price \* 100)' orders/invoices.py
sed -i 's/int(order.price \* 100)/round(order.price * 100)/' orders/invoices.py
git commit --quiet --all --message "Round prices to the nearest cent"
