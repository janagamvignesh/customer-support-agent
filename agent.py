import operator
import os
import re
from glob import glob
from typing import Annotated, TypedDict

import faiss
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from ollama import chat
from sentence_transformers import SentenceTransformer

from tools import check_order, create_ticket, escalate, refund_status, request_refund

SYSTEM = """You are a friendly customer support agent for an online shop.
Reply in one or two short sentences.
If a tool result is given, use only that result. Never invent details.
If you do not know something, say you do not know."""

chunks = []
for path in glob("data/policies/*.txt"):
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line and not line.endswith(":"):
                chunks.append((line, os.path.basename(path)))

embedder = SentenceTransformer("all-MiniLM-L6-v2")
vectors = embedder.encode([text for text, source in chunks], normalize_embeddings=True)
index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)
MIN_SCORE = 0.45
POLICY_WORDS = ["policy", "how long", "how many", "how much", "how soon", "how do", "how can", "can i", "do you", "what", "when", "which", "who", "why"]
STATUS_WORDS = ["status", "track", "where is"]
REFUND_STATUS_WORDS = ["status", "update", "progress", "approved", "rejected", "pending"]
ACTION_WORDS = ["want", "need", "request", "please", "start", "process"]
SMALL_TALK = {"hello", "hi", "hey", "thanks", "thank", "bye", "goodbye", "morning", "evening"}


class State(TypedDict):
    messages: Annotated[list, operator.add]
    order_id: str
    email: str
    tool_result: str
    tool_name: str
    context: str
    sources: str


def extract_node(state):
    text = state["messages"][-1]["content"]
    update = {"tool_result": "", "tool_name": ""}
    order = re.search(r"\bA\d{3}\b", text, re.IGNORECASE)
    email = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    if order:
        update["order_id"] = order.group().upper()
    if email:
        update["email"] = email.group().lower()
    return update


def act_node(state):
    message = state["messages"][-1]["content"]
    text = message.lower()

    is_question = any(word in text for word in POLICY_WORDS)
    asks_status = any(word in text for word in STATUS_WORDS)
    asks_refund = "refund" in text or "money back" in text
    asks_refund_status = asks_refund and any(word in text for word in REFUND_STATUS_WORDS)
    has_details = "@" in message or re.search(r"\bA\d{3}\b", message, re.IGNORECASE)
    wants_action = has_details or asks_status or any(word in text for word in ACTION_WORDS)

    if is_question and "@" not in message and not asks_status and not asks_refund_status:
        return {"tool_result": ""}
    if asks_refund_status:
        name = "refund_status"
    elif asks_refund:
        if not wants_action:
            return {"tool_result": ""}
        name = "refund"
    elif "ticket" in text or "complaint" in text:
        name = "ticket"
    elif has_details or asks_status or any(word in text for word in ["track", "deliver", "where"]):
        name = "order"
    else:
        return {"tool_result": ""}

    order_id = state.get("order_id")
    email = state.get("email")
    if not order_id or not email:
        return {"tool_result": "We need your order ID and registered email first.", "tool_name": name}

    if name == "order":
        result = check_order(order_id, email)
    elif name == "ticket":
        result = create_ticket(order_id, email, message)
    elif name == "refund_status":
        result = refund_status(order_id, email)
    else:
        result = request_refund(order_id, email, message)

    print("[tool]", name, "->", result)
    return {"tool_result": result, "tool_name": name}


def policy_node(state):
    if state["tool_result"]:
        return {"context": "", "sources": ""}

    question = state["messages"][-1]["content"]
    query = embedder.encode([question], normalize_embeddings=True)
    scores, ids = index.search(query, 3)
    found = [(chunks[i], float(s)) for s, i in zip(scores[0], ids[0]) if s >= MIN_SCORE]
    print("[rag] scores:", [round(s, 2) for chunk, s in found])

    context = "\n".join(chunk[0] for chunk, s in found)
    sources = ", ".join(sorted({chunk[1] for chunk, s in found}))
    return {"context": context, "sources": sources}


def strip_source(text):
    return re.sub(r"\s*\(Source:[^)]*\)", "", text).strip()


def reply_node(state):
    if state["tool_result"]:
        return {"messages": [{"role": "assistant", "content": state["tool_result"]}]}

    words = set(re.findall(r"[a-z]+", state["messages"][-1]["content"].lower()))
    if not state["context"] and not (words & SMALL_TALK):
        ticket_id = escalate(state["messages"][-1]["content"])
        reply = f"Sorry, I do not have information about that. I have passed your question to our support team (ticket {ticket_id})."
        return {"messages": [{"role": "assistant", "content": reply}]}

    system = SYSTEM
    if state["context"]:
        system += "\nShop policy:\n" + state["context"] + "\nAnswer only from this policy."

    history = [{"role": m["role"], "content": strip_source(m["content"])} for m in state["messages"]]
    messages = [{"role": "system", "content": system}] + history
    response = chat(model="qwen2.5:1.5b", messages=messages, options={"temperature": 0})
    text = strip_source(response.message.content)
    if state["context"]:
        text += f"\n(Source: {state['sources']})"
    return {"messages": [{"role": "assistant", "content": text}]}


builder = StateGraph(State)
builder.add_node("extract", extract_node)
builder.add_node("act", act_node)
builder.add_node("policy", policy_node)
builder.add_node("reply", reply_node)
builder.add_edge(START, "extract")
builder.add_edge("extract", "act")
builder.add_edge("act", "policy")
builder.add_edge("policy", "reply")
builder.add_edge("reply", END)
app = builder.compile(checkpointer=MemorySaver())

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "customer-1"}}
    print("Type 'quit' to stop.")
    while True:
        question = input("Customer: ")
        if question.strip().lower() == "quit":
            break
        result = app.invoke({"messages": [{"role": "user", "content": question}]}, config)
        print("Agent:", result["messages"][-1]["content"])