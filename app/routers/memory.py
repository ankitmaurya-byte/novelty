from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import MemoryCreate, MemoryUpdate, MemoryOut
from app.logger import get_logger, format_error_stack

logger = get_logger("routers.memory")

router = APIRouter()


@router.get("/{project_id}", response_model=list[MemoryOut])
def list_memories(project_id: str, category: str | None = None):
    try:
        q = supabase.table("project_memory").select("*").eq("project_id", project_id)
        if category:
            q = q.eq("category", category)
        res = q.order("created_at", desc=True).execute()
        return res.data
    except Exception as e:
        logger.error("Failed to list memories :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to list memories :: {str(e)}")


@router.post("/{project_id}", response_model=MemoryOut, status_code=201)
def create_memory(project_id: str, body: MemoryCreate):
    try:
        logger.info("Creating memory :: project=%s :: category=%s :: key=%s", project_id, body.category, body.key)
        data = body.model_dump()
        data["project_id"] = project_id
        res = supabase.table("project_memory").upsert(
            data, on_conflict="project_id,category,key"
        ).execute()
        return res.data[0]
    except Exception as e:
        logger.error("Failed to create memory :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to create memory :: {str(e)}")


@router.get("/{project_id}/search")
def search_memory(project_id: str, q: str):
    """Search memory content by keyword (simple ilike search)."""
    try:
        res = (
            supabase.table("project_memory")
            .select("*")
            .eq("project_id", project_id)
            .ilike("content", f"%{q}%")
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to search memory :: project=%s :: query=%s :: %s", project_id, q, format_error_stack(e))
        raise HTTPException(500, f"Failed to search memory :: {str(e)}")


@router.delete("/{project_id}/{memory_id}", status_code=204)
def delete_memory(project_id: str, memory_id: str):
    try:
        logger.info("Deleting memory :: project=%s :: memory=%s", project_id, memory_id)
        supabase.table("project_memory").delete().eq("id", memory_id).eq("project_id", project_id).execute()
    except Exception as e:
        logger.error("Failed to delete memory :: project=%s :: memory=%s :: %s", project_id, memory_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to delete memory :: {str(e)}")
