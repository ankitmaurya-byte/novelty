from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import ChatRequest, ChatResponse, MessageOut
from app.services.chat_service import chat

router = APIRouter()


@router.post("/{project_id}", response_model=ChatResponse)
def send_message(project_id: str, body: ChatRequest):
    """Send a message in a project conversation. Creates a new conversation if none specified."""
    # Verify project exists
    proj = supabase.table("projects").select("id").eq("id", project_id).execute()
    if not proj.data:
        raise HTTPException(404, "Project not found")

    result = chat(project_id, body.message, body.conversation_id)
    return result


@router.get("/{project_id}/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def get_messages(project_id: str, conversation_id: str):
    """Get all messages in a conversation."""
    res = (
        supabase.table("messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .order("created_at")
        .execute()
    )
    return res.data
