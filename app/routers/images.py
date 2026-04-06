from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import ImageGenerateRequest, ImageOut, ImageAnalyzeRequest
from app.services.image_service import generate_image, analyze_image_with_gemini
from app.logger import get_logger, format_error_stack

logger = get_logger("routers.images")

router = APIRouter()


@router.get("/{project_id}", response_model=list[ImageOut])
def list_images(project_id: str):
    try:
        res = (
            supabase.table("images")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to list images :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Failed to list images :: {str(e)}")


@router.post("/{project_id}/generate", response_model=ImageOut, status_code=201)
def generate(project_id: str, body: ImageGenerateRequest):
    """Generate an image for a project."""
    try:
        logger.info("Image generation request :: project=%s :: prompt=%s", project_id, body.prompt[:80])
        result = generate_image(body.prompt, project_id, body.conversation_id)
        return result
    except Exception as e:
        logger.error("Image generation failed :: project=%s :: %s", project_id, format_error_stack(e))
        raise HTTPException(500, f"Image generation failed :: {str(e)}")


@router.post("/analyze")
def analyze(body: ImageAnalyzeRequest):
    """Analyze an image using Gemini."""
    try:
        logger.info("Image analysis request :: image_id=%s", body.image_id)
        analysis = analyze_image_with_gemini(body.image_id, body.question)
        return {"image_id": body.image_id, "analysis": analysis}
    except Exception as e:
        logger.error("Image analysis failed :: image_id=%s :: %s", body.image_id, format_error_stack(e))
        raise HTTPException(500, f"Image analysis failed :: {str(e)}")
