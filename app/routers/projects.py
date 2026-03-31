from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import (
    ProjectCreate, ProjectUpdate, ProjectOut,
    BriefCreate, BriefUpdate, BriefOut,
    ConversationCreate, ConversationOut,
)

router = APIRouter()


# ---- Projects CRUD ----

@router.get("/", response_model=list[ProjectOut])
def list_projects():
    res = supabase.table("projects").select("*").order("created_at", desc=True).execute()
    return res.data


@router.post("/", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate):
    res = supabase.table("projects").insert(body.model_dump()).execute()
    return res.data[0]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str):
    res = supabase.table("projects").select("*").eq("id", project_id).execute()
    if not res.data:
        raise HTTPException(404, "Project not found")
    return res.data[0]


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, body: ProjectUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    if not data:
        raise HTTPException(400, "No fields to update")
    res = supabase.table("projects").update(data).eq("id", project_id).execute()
    if not res.data:
        raise HTTPException(404, "Project not found")
    return res.data[0]


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str):
    supabase.table("projects").delete().eq("id", project_id).execute()


# ---- Briefs ----

@router.get("/{project_id}/brief", response_model=BriefOut)
def get_brief(project_id: str):
    res = supabase.table("project_briefs").select("*").eq("project_id", project_id).execute()
    if not res.data:
        raise HTTPException(404, "Brief not found")
    return res.data[0]


@router.post("/{project_id}/brief", response_model=BriefOut, status_code=201)
def create_brief(project_id: str, body: BriefCreate):
    # Verify project exists
    proj = supabase.table("projects").select("id").eq("id", project_id).execute()
    if not proj.data:
        raise HTTPException(404, "Project not found")
    data = body.model_dump()
    data["project_id"] = project_id
    res = supabase.table("project_briefs").insert(data).execute()
    return res.data[0]


@router.patch("/{project_id}/brief", response_model=BriefOut)
def update_brief(project_id: str, body: BriefUpdate):
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    if not data:
        raise HTTPException(400, "No fields to update")
    res = supabase.table("project_briefs").update(data).eq("project_id", project_id).execute()
    if not res.data:
        raise HTTPException(404, "Brief not found")
    return res.data[0]


# ---- Conversations ----

@router.get("/{project_id}/conversations", response_model=list[ConversationOut])
def list_conversations(project_id: str):
    res = (
        supabase.table("conversations")
        .select("*")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data


@router.post("/{project_id}/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(project_id: str, body: ConversationCreate):
    proj = supabase.table("projects").select("id").eq("id", project_id).execute()
    if not proj.data:
        raise HTTPException(404, "Project not found")
    data = body.model_dump()
    data["project_id"] = project_id
    res = supabase.table("conversations").insert(data).execute()
    return res.data[0]
