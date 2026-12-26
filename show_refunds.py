import sqlite3

connection = sqlite3.connect("shop.db")
for row in connection.execute("SELECT refund_id, order_id, status FROM refunds"):
    print(row)