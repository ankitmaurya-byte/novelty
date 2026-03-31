from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.models import ImageGenerateRequest, ImageOut, ImageAnalyzeRequest
from app.services.image_service import generate_image, analyze_image_with_gemini

router = APIRouter()


@router.get("/{project_id}", response_model=list[ImageOut])
def list_images(project_id: str):
    res = (
        supabase.table("images")
        .select("*")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data


@router.post("/{project_id}/generate", response_model=ImageOut, status_code=201)
def generate(project_id: str, body: ImageGenerateRequest):
    """Generate an image for a project."""
    result = generate_image(body.prompt, project_id, body.conversation_id)
    return result


@router.post("/analyze")
def analyze(body: ImageAnalyzeRequest):
    """Analyze an image using Gemini."""
    analysis = analyze_image_with_gemini(body.image_id, body.question)
    return {"image_id": body.image_id, "analysis": analysis}
