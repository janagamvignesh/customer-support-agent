import os
import secrets
import sqlite3
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from agent import app as agent_app
from tools import DB_PATH

api = FastAPI(title="Customer Support Agent")
MANAGER_KEY = os.environ.get("MANAGER_KEY", "vignesh@123")


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    tool: str


class Decision(BaseModel):
    decision: Literal["approved", "rejected"]


def require_manager(x_manager_key: str = Header(default="")):
    if not secrets.compare_digest(x_manager_key.encode(), MANAGER_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid manager key")


def open_db():
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS refunds (refund_id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, reason TEXT, status TEXT)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS tickets (ticket_id INTEGER PRIMARY KEY, order_id TEXT, problem TEXT, status TEXT)"
    )
    return connection


@api.get("/health")
def health():
    return {"status": "ok"}


@api.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    config = {"configurable": {"thread_id": request.session_id}}
    result = agent_app.invoke(
        {"messages": [{"role": "user", "content": request.message}]}, config
    )
    return ChatResponse(
        reply=result["messages"][-1]["content"],
        tool=result.get("tool_name", ""),
    )


@api.get("/manager/refunds", dependencies=[Depends(require_manager)])
def pending_refunds():
    connection = open_db()
    rows = connection.execute(
        "SELECT refund_id, order_id, reason FROM refunds WHERE status = 'pending'"
    ).fetchall()
    connection.close()
    return [{"refund_id": r[0], "order_id": r[1], "reason": r[2]} for r in rows]


@api.post("/manager/refunds/{refund_id}", dependencies=[Depends(require_manager)])
def decide_refund(refund_id: int, body: Decision):
    connection = open_db()
    cursor = connection.execute(
        "UPDATE refunds SET status = ? WHERE refund_id = ? AND status = 'pending'",
        (body.decision, refund_id),
    )
    connection.commit()
    changed = cursor.rowcount
    connection.close()
    if changed == 0:
        raise HTTPException(status_code=404, detail="No pending refund with this ID")
    return {"refund_id": refund_id, "status": body.decision}


@api.get("/manager/escalations", dependencies=[Depends(require_manager)])
def escalations():
    connection = open_db()
    rows = connection.execute(
        "SELECT ticket_id, problem FROM tickets WHERE status = 'needs_human'"
    ).fetchall()
    connection.close()
    return [{"ticket_id": r[0], "question": r[1]} for r in rows]


@api.post("/manager/escalations/{ticket_id}/close", dependencies=[Depends(require_manager)])
def close_escalation(ticket_id: int):
    connection = open_db()
    cursor = connection.execute(
        "UPDATE tickets SET status = 'closed' WHERE ticket_id = ? AND status = 'needs_human'",
        (ticket_id,),
    )
    connection.commit()
    changed = cursor.rowcount
    connection.close()
    if changed == 0:
        raise HTTPException(status_code=404, detail="No open escalation with this ID")
    return {"ticket_id": ticket_id, "status": "closed"}