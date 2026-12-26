import os
import sqlite3
from datetime import date

DB_PATH = os.environ.get("SHOP_DB", "shop.db")


def check_order(order_id, email):
    connection = sqlite3.connect(DB_PATH)
    row = connection.execute(
        "SELECT item, status, delivered_on FROM orders WHERE order_id = ? AND email = ?",
        (order_id, email),
    ).fetchone()
    connection.close()

    if row is None:
        return "No order found for this ID and email."

    item, status, delivered_on = row
    if delivered_on:
        return f"Your {item} (order {order_id}) is {status.lower()}. It was delivered on {delivered_on}."
    return f"Your {item} (order {order_id}) is {status.lower()}. It has not been delivered yet."


def create_ticket(order_id, email, problem):
    if check_order(order_id, email).startswith("No order"):
        return "Ticket not created. Order ID and email do not match."

    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS tickets (ticket_id INTEGER PRIMARY KEY, order_id TEXT, problem TEXT, status TEXT)"
    )
    cursor = connection.execute(
        "INSERT INTO tickets (order_id, problem, status) VALUES (?, ?, 'open')",
        (order_id, problem),
    )
    connection.commit()
    ticket_id = cursor.lastrowid
    connection.close()
    return f"Ticket {ticket_id} created."


def request_refund(order_id, email, reason):
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS refunds (refund_id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, reason TEXT, status TEXT)"
    )
    order = connection.execute(
        "SELECT delivered_on FROM orders WHERE order_id = ? AND email = ?",
        (order_id, email),
    ).fetchone()
    old = connection.execute(
        "SELECT status FROM refunds WHERE order_id = ?", (order_id,)
    ).fetchone()

    if order is None:
        message = "No order found for this ID and email."
    elif old:
        message = f"A refund request already exists. Status: {old[0]}."
    elif order[0] is None:
        message = "Refund not possible: the order is not delivered yet."
    elif (date.today() - date.fromisoformat(order[0])).days > 7:
        message = "Refund not possible: more than 7 days since delivery."
    else:
        connection.execute(
            "INSERT INTO refunds (order_id, reason, status) VALUES (?, ?, 'pending')",
            (order_id, reason),
        )
        connection.commit()
        message = "Refund request created. It is pending manager approval."

    connection.close()
    return message
def escalate(question):
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS tickets (ticket_id INTEGER PRIMARY KEY, order_id TEXT, problem TEXT, status TEXT)"
    )
    cursor = connection.execute(
        "INSERT INTO tickets (order_id, problem, status) VALUES ('', ?, 'needs_human')",
        (question,),
    )
    connection.commit()
    ticket_id = cursor.lastrowid
    connection.close()
    return ticket_id
def refund_status(order_id, email):
    if check_order(order_id, email).startswith("No order"):
        return "No order found for this ID and email."

    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS refunds (refund_id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, reason TEXT, status TEXT)"
    )
    row = connection.execute(
        "SELECT status FROM refunds WHERE order_id = ?", (order_id,)
    ).fetchone()
    connection.close()

    if row is None:
        return f"No refund request found for order {order_id}."
    if row[0] == "pending":
        return f"Your refund request for order {order_id} is pending. It is waiting for the manager's decision."
    return f"Your refund request for order {order_id} is {row[0]}."