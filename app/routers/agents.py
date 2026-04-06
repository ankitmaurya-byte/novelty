from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import AgentJobOut
from app.services.agent_service import trigger_organize_agent, get_job_status
from app.logger import get_logger, format_error_stack

logger = get_logger("routers.agents")

router = APIRouter()


@router.post("/{project_id}/organize", response_model=AgentJobOut, status_code=202)
def trigger_organize(project_id: str):
    """Trigger the background agent to organize project data into structured memory."""
    try:
        proj = supabase.table("projects").select("id").eq("id", project_id).execute()
        if not proj.data:
            raise HTTPException(404, "Project not found")
        logger.info("Triggering organize agent :: project=%s", project_id)
        job = trigger_organize_agent(project_id)
        return job
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to trigger organize agent :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to trigger organize agent :: {str(e)}")


@router.get("/jobs/{job_id}", response_model=AgentJobOut)
def poll_job(job_id: str):
    """Poll the status of a background agent job."""
    try:
        job = get_job_status(job_id)
        if not job:
            raise HTTPException(404, "Job not found")
        return job
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to poll job :: job=%s :: %s", job_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to poll job :: {str(e)}")


@router.get("/{project_id}/jobs", response_model=list[AgentJobOut])
def list_jobs(project_id: str):
    """List all agent jobs for a project."""
    try:
        res = (
            supabase.table("agent_jobs")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to list jobs :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to list jobs :: {str(e)}")
