import sqlite3

answer = input("This deletes ALL refund requests and tickets (demo data). Continue? (y/n) ").strip().lower()
if answer != "y":
    raise SystemExit("Nothing deleted.")

connection = sqlite3.connect("shop.db")
for table in ["refunds", "tickets"]:
    try:
        count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        connection.execute(f"DELETE FROM {table}")
        print(f"Deleted {count} rows from {table}.")
    except sqlite3.OperationalError:
        print(f"No {table} table yet, nothing to delete.")
connection.commit()
connection.close()
print("Done. Orders were not changed.")