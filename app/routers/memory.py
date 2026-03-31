from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import MemoryCreate, MemoryUpdate, MemoryOut

router = APIRouter()


@router.get("/{project_id}", response_model=list[MemoryOut])
def list_memories(project_id: str, category: str | None = None):
    q = supabase.table("project_memory").select("*").eq("project_id", project_id)
    if category:
        q = q.eq("category", category)
    res = q.order("created_at", desc=True).execute()
    return res.data


@router.post("/{project_id}", response_model=MemoryOut, status_code=201)
def create_memory(project_id: str, body: MemoryCreate):
    data = body.model_dump()
    data["project_id"] = project_id
    res = supabase.table("project_memory").upsert(
        data, on_conflict="project_id,category,key"
    ).execute()
    return res.data[0]


@router.get("/{project_id}/search")
def search_memory(project_id: str, q: str):
    """Search memory content by keyword (simple ilike search)."""
    res = (
        supabase.table("project_memory")
        .select("*")
        .eq("project_id", project_id)
        .ilike("content", f"%{q}%")
        .execute()
    )
    return res.data


@router.delete("/{project_id}/{memory_id}", status_code=204)
def delete_memory(project_id: str, memory_id: str):
    supabase.table("project_memory").delete().eq("id", memory_id).eq("project_id", project_id).execute()
