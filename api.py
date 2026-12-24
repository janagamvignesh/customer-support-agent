from fastapi import FastAPI
from pydantic import BaseModel

from agent import app as agent_app

api = FastAPI(title="Customer Support Agent")


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    tool: str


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