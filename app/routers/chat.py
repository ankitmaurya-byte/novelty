from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import ChatRequest, ChatResponse, MessageOut
from app.services.chat_service import chat
from app.logger import get_logger, format_error_stack

logger = get_logger("routers.chat")

router = APIRouter()


@router.post("/{project_id}", response_model=ChatResponse)
def send_message(project_id: str, body: ChatRequest):
    """Send a message in a project conversation. Creates a new conversation if none specified."""
    try:
        # Verify project exists
        proj = supabase.table("projects").select("id").eq("id", project_id).execute()
        if not proj.data:
            raise HTTPException(404, "Project not found")

        logger.info("Chat message received :: project=%s :: conversation=%s", project_id, body.conversation_id)
        result = chat(project_id, body.message, body.conversation_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Chat request failed :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Chat request failed :: {str(e)}")


@router.get("/{project_id}/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def get_messages(project_id: str, conversation_id: str):
    """Get all messages in a conversation."""
    try:
        res = (
            supabase.table("messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .order("created_at")
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to get messages :: conversation=%s :: %s", conversation_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to get messages :: {str(e)}")
