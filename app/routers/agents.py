from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import AgentJobOut
from app.services.agent_service import trigger_organize_agent, get_job_status

router = APIRouter()


@router.post("/{project_id}/organize", response_model=AgentJobOut, status_code=202)
def trigger_organize(project_id: str):
    """Trigger the background agent to organize project data into structured memory."""
    proj = supabase.table("projects").select("id").eq("id", project_id).execute()
    if not proj.data:
        raise HTTPException(404, "Project not found")
    job = trigger_organize_agent(project_id)
    return job


@router.get("/jobs/{job_id}", response_model=AgentJobOut)
def poll_job(job_id: str):
    """Poll the status of a background agent job."""
    job = get_job_status(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/{project_id}/jobs", response_model=list[AgentJobOut])
def list_jobs(project_id: str):
    """List all agent jobs for a project."""
    res = (
        supabase.table("agent_jobs")
        .select("*")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data
