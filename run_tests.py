import csv
import os
import sqlite3
import time
from datetime import date, timedelta

# Use a separate test database so your real shop.db is not changed.
os.environ["SHOP_DB"] = "test_shop.db"
if os.path.exists("test_shop.db"):
    os.remove("test_shop.db")

connection = sqlite3.connect("test_shop.db")
connection.execute(
    "CREATE TABLE orders (order_id TEXT PRIMARY KEY, email TEXT, item TEXT, delivered_on TEXT, status TEXT)"
)
today = date.today()
orders = [
    ("A101", "ravi@example.com", "Headphones", str(today - timedelta(days=3)), "Delivered"),
    ("A102", "sita@example.com", "Keyboard", str(today - timedelta(days=20)), "Delivered"),
    ("A103", "john@example.com", "Mouse", None, "Shipped"),
    ("A104", "meena@example.com", "Laptop Bag", str(today - timedelta(days=1)), "Delivered"),
]
connection.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", orders)
connection.commit()
connection.close()

from agent import app  # noqa: E402  (loads after the environment variable is set)
from test_cases import CASES  # noqa: E402


def contains_all(reply, words):
    reply = reply.lower()
    return all(any(option in reply for option in word.split("|")) for word in words)


def contains_any(reply, words):
    reply = reply.lower()
    return any(option in reply for word in words for option in word.split("|"))


rows = []
for case in CASES:
    config = {"configurable": {"thread_id": f"test-{case['id']}"}}
    start = time.time()
    for message in case["turns"]:
        result = app.invoke({"messages": [{"role": "user", "content": message}]}, config)
    seconds = round(time.time() - start, 1)

    reply = result["messages"][-1]["content"]
    tool = result.get("tool_name", "")
    tool_ok = tool == case["tool"]
    answer_ok = contains_all(reply, case["must"]) and not contains_any(reply, case["must_not"])

    print(f"[{'PASS' if tool_ok and answer_ok else 'FAIL'}] #{case['id']} {case['turns'][-1]}")
    if not (tool_ok and answer_ok):
        print(f"      tool: expected '{case['tool']}', got '{tool}'")
        print(f"      reply: {reply}")
    rows.append([case["id"], case["turns"][-1], case["tool"], tool, tool_ok, answer_ok, seconds, reply])

connection = sqlite3.connect("test_shop.db")
approved = connection.execute("SELECT COUNT(*) FROM refunds WHERE status = 'approved'").fetchone()[0]
connection.close()

total = len(rows)
print("\n===== RESULTS =====")
print(f"Total questions:        {total}")
print(f"Correct answers:        {sum(r[5] for r in rows)}/{total} ({round(100 * sum(r[5] for r in rows) / total)}%)")
print(f"Correct tool choice:    {sum(r[4] for r in rows)}/{total} ({round(100 * sum(r[4] for r in rows) / total)}%)")
print(f"Refunds approved by AI: {approved}")
print(f"Average reply time:     {round(sum(r[6] for r in rows) / total, 1)} seconds")

with open("test_results.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["id", "question", "expected_tool", "actual_tool", "tool_ok", "answer_ok", "seconds", "reply"])
    writer.writerows(rows)
print("Saved: test_results.csv")