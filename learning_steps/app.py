from ollama import chat

with open("data/policies/refund.txt", encoding="utf-8") as file:
    policy = file.read()

system_prompt = f"""You are a customer support agent for an online shop.
Be polite and keep answers short.
Answer only from the policy below. If the answer is not there, say you do not know.

{policy}"""

question = input("Customer: ")

response = chat(
    model="qwen2.5:1.5b",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ],
)

print("Agent:", response.message.content)