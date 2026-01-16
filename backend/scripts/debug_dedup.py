class MockOrder:
    def __init__(self, order_id, total_amount, fixed_fee, product):
        self.order_id = order_id
        self.total_amount = total_amount
        self.fixed_fee = fixed_fee
        self.product = product

# Simulate 2 orders.
# Order 1: 2 items. Order Total 100. Fee 10.
# Order 2: 1 item. Order Total 50. Fee 5.
orders = [
    MockOrder(order_id="A", total_amount=100.0, fixed_fee=10.0, product="Item 1"),
    MockOrder(order_id="A", total_amount=100.0, fixed_fee=10.0, product="Item 2"),
    MockOrder(order_id="B", total_amount=50.0, fixed_fee=5.0, product="Item 3"),
]

# Current Logic in main.py
unique_orders = {}
for o in orders:
    if o.order_id not in unique_orders:
        unique_orders[o.order_id] = o

total_revenue = sum(o.total_amount for o in unique_orders.values())
total_fixed_fee = sum(o.fixed_fee for o in unique_orders.values())

print(f"Total Revenue: {total_revenue} (Expected 150.0)")
print(f"Total Fixed Fee: {total_fixed_fee} (Expected 15.0)")

if total_revenue == 150.0 and total_fixed_fee == 15.0:
    print("LOGIC VERIFIED: CORRECT")
else:
    print("LOGIC VERIFIED: FAILED")
