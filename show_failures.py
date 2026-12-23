import csv

with open("test_results.csv", encoding="utf-8") as file:
    for row in csv.DictReader(file):
        if row["tool_ok"] != "True" or row["answer_ok"] != "True":
            print("#" + row["id"], row["question"])
            print("   expected tool:", repr(row["expected_tool"]), "| got:", repr(row["actual_tool"]))
            print("   reply:", row["reply"])
            print()