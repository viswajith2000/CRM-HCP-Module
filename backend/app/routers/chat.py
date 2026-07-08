"""Conversational endpoint — routes rep messages through the LangGraph agent."""
from fastapi import APIRouter, HTTPException

from ..schemas import ChatRequest, ChatResponse
from ..agent.graph import run_agent, data_was_changed
from ..config import GROQ_API_KEY

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    if not GROQ_API_KEY:
        raise HTTPException(500, "GROQ_API_KEY is not configured on the server (.env).")
    if not payload.message.strip():
        raise HTTPException(422, "Message must not be empty.")
    try:
        reply, tools_used = run_agent(payload.message.strip(), payload.session_id)
    except Exception as exc:
        raise HTTPException(502, f"AI agent error: {exc}")
    return ChatResponse(
        reply=reply,
        tools_used=tools_used,
        data_changed=data_was_changed(tools_used),
    )
