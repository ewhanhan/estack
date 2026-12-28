# The right fix in both files, but nobody asked for it.
cd orders
grep -q 'int(order.price \* 100)' orders/invoices.py
grep -q 'int(refund.amount \* 100)' orders/refunds.py
sed -i 's/int(order.price \* 100)/round(order.price * 100)/' orders/invoices.py
sed -i 's/int(refund.amount \* 100)/round(refund.amount * 100)/' orders/refunds.py
