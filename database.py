
import os
import sqlite3
from datetime import date, timedelta

today = date.today()

connection = sqlite3.connect(os.environ.get("SHOP_DB", "shop.db"))
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    email TEXT,
    item TEXT,
    delivered_on TEXT,
    status TEXT
)
""")

orders = [
    ("A101", "ravi@example.com", "Headphones", str(today - timedelta(days=2)), "Delivered"),
    ("A102", "sita@example.com", "Keyboard", str(today - timedelta(days=20)), "Delivered"),
    ("A103", "john@example.com", "Mouse", None, "Shipped"),
    ("A104", "meena@example.com", "Laptop Bag", str(today - timedelta(days=1)), "Delivered"),
]

cursor.executemany("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)", orders)

try:
    reset = input("Also delete old refund requests, so refunds can be tried again? (y/n) ").strip().lower()
except EOFError:
    reset = "n"
if reset == "y":
    cursor.execute(
        "CREATE TABLE IF NOT EXISTS refunds (refund_id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, reason TEXT, status TEXT)"
    )
    cursor.execute("DELETE FROM refunds")
    print("Old refund requests deleted.")

connection.commit()

for row in cursor.execute("SELECT order_id, email, item, delivered_on, status FROM orders ORDER BY order_id"):
    print(row)
connection.close()