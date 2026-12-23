from ollama import chat
from tools import check_order

system_prompt = """You are a customer support agent.
If the message has an order ID and an email, call the check_order tool immediately.
Do not ask the customer to confirm them.
If the ID or email is missing, ask for it.
For greetings, reply normally without tools."""

question = input("Customer: ")

messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": question},
]

response = chat(model="qwen2.5:1.5b", messages=messages,
                tools=[check_order], options={"temperature": 0})

if response.message.tool_calls:
    messages.append(response.message)
    for call in response.message.tool_calls:
        if call.function.name == "check_order":
            result = check_order(**call.function.arguments)
        else:
            result = "Unknown tool."
        print("[tool]", call.function.name, "->", result)
        messages.append({"role": "tool", "tool_name": call.function.name, "content": result})

    response = chat(model="qwen2.5:1.5b", messages=messages,
                    options={"temperature": 0})

print("Agent:", response.message.content)