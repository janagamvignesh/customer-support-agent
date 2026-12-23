import sqlite3

connection = sqlite3.connect("shop.db")
pending = connection.execute(
    "SELECT refund_id, order_id, reason FROM refunds WHERE status = 'pending'"
).fetchall()

if not pending:
    print("No pending refunds.")

for refund_id, order_id, reason in pending:
    print(f"\nRefund {refund_id} | Order {order_id}")
    print("Reason:", reason)
    choice = input("Approve (a), reject (r) or skip (s)? ").strip().lower()
    if choice == "a":
        new_status = "approved"
    elif choice == "r":
        new_status = "rejected"
    else:
        continue
    connection.execute(
        "UPDATE refunds SET status = ? WHERE refund_id = ?", (new_status, refund_id)
    )
    connection.commit()
    print("Saved:", new_status)

connection.close()