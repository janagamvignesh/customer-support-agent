import sqlite3

connection = sqlite3.connect("shop.db")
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
    ("A101", "ravi@example.com", "Headphones", "2026-12-18", "Delivered"),
    ("A102", "sita@example.com", "Keyboard", "2026-12-01", "Delivered"),
    ("A103", "john@example.com", "Mouse", None, "Shipped"),
]

cursor.executemany("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)", orders)
connection.commit()

cursor.execute(
    "SELECT item, status FROM orders WHERE order_id = ? AND email = ?",
    ("A101", "Ravi@example.com"),
)
print(cursor.fetchone())
connection.close()