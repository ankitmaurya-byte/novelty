from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import (
    ProjectCreate, ProjectUpdate, ProjectOut,
    BriefCreate, BriefUpdate, BriefOut,
    ConversationCreate, ConversationOut,
)
from app.logger import get_logger, format_error_stack

logger = get_logger("routers.projects")

router = APIRouter()


# ---- Projects CRUD ----

@router.get("/", response_model=list[ProjectOut])
def list_projects():
    try:
        res = supabase.table("projects").select("*").order("created_at", desc=True).execute()
        return res.data
    except Exception as e:
        logger.error("Failed to list projects :: %s", format_error_stack(e))
        raise HTTPException(500, f"Failed to list projects :: {str(e)}")


@router.post("/", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate):
    try:
        logger.info("Creating project :: name=%s", body.name)
        res = supabase.table("projects").insert(body.model_dump()).execute()
        return res.data[0]
    except Exception as e:
        logger.error("Failed to create project :: name=%s :: %s", body.name, format_error_stack(e))
        raise HTTPException(500, f"Failed to create project :: {str(e)}")


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str):
    try:
        res = supabase.table("projects").select("*").eq("id", project_id).execute()
        if not res.data:
            raise HTTPException(404, "Project not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get project :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to get project :: {str(e)}")


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, body: ProjectUpdate):
    try:
        data = {k: v for k, v in body.model_dump().items() if v is not None}
        if not data:
            raise HTTPException(400, "No fields to update")
        res = supabase.table("projects").update(data).eq("id", project_id).execute()
        if not res.data:
            raise HTTPException(404, "Project not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update project :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to update project :: {str(e)}")


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str):
    try:
        logger.info("Deleting project :: project=%s", project_id)
        supabase.table("projects").delete().eq("id", project_id).execute()
    except Exception as e:
        logger.error("Failed to delete project :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to delete project :: {str(e)}")


# ---- Briefs ----

@router.get("/{project_id}/brief", response_model=BriefOut)
def get_brief(project_id: str):
    try:
        res = supabase.table("project_briefs").select("*").eq("project_id", project_id).execute()
        if not res.data:
            raise HTTPException(404, "Brief not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get brief :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to get brief :: {str(e)}")


@router.post("/{project_id}/brief", response_model=BriefOut, status_code=201)
def create_brief(project_id: str, body: BriefCreate):
    try:
        proj = supabase.table("projects").select("id").eq("id", project_id).execute()
        if not proj.data:
            raise HTTPException(404, "Project not found")
        data = body.model_dump()
        data["project_id"] = project_id
        logger.info("Creating brief :: project=%s :: title=%s", project_id, body.title)
        res = supabase.table("project_briefs").insert(data).execute()
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create brief :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to create brief :: {str(e)}")


@router.patch("/{project_id}/brief", response_model=BriefOut)
def update_brief(project_id: str, body: BriefUpdate):
    try:
        data = {k: v for k, v in body.model_dump().items() if v is not None}
        if not data:
            raise HTTPException(400, "No fields to update")
        res = supabase.table("project_briefs").update(data).eq("project_id", project_id).execute()
        if not res.data:
            raise HTTPException(404, "Brief not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update brief :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to update brief :: {str(e)}")


# ---- Conversations ----

@router.get("/{project_id}/conversations", response_model=list[ConversationOut])
def list_conversations(project_id: str):
    try:
        res = (
            supabase.table("conversations")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to list conversations :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to list conversations :: {str(e)}")


@router.post("/{project_id}/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(project_id: str, body: ConversationCreate):
    try:
        proj = supabase.table("projects").select("id").eq("id", project_id).execute()
        if not proj.data:
            raise HTTPException(404, "Project not found")
        data = body.model_dump()
        data["project_id"] = project_id
        logger.info("Creating conversation :: project=%s", project_id)
        res = supabase.table("conversations").insert(data).execute()
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create conversation :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to create conversation :: {str(e)}")
