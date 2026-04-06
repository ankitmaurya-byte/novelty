"""Image generation (mock) and Gemini analysis service."""

import base64
import httpx
import uuid
from io import BytesIO

from google import genai
from PIL import Image

from app.config import GEMINI_API_KEY, IMAGE_API_KEY
from app.database import supabase
from app.logger import get_logger, format_error_stack

logger = get_logger("services.image")


def generate_image(prompt: str, project_id: str, conversation_id: str | None = None) -> dict:
    """
    Generate an image from a prompt.

    Tries Stability AI first. If no API key or it fails, falls back to a
    mock placeholder image so the rest of the pipeline still works.
    """
    try:
        logger.info("Generating image :: project=%s :: prompt=%s", project_id, prompt[:80])
        image_url = _try_stability(prompt) if IMAGE_API_KEY else None
        if image_url is None:
            logger.info("Using mock image generator :: project=%s", project_id)
            image_url = _mock_image(prompt)

        data = {
            "project_id": project_id,
            "prompt": prompt,
            "image_url": image_url,
            "metadata": {"generator": "stability" if IMAGE_API_KEY else "mock"},
        }
        if conversation_id:
            data["conversation_id"] = conversation_id

        res = supabase.table("images").insert(data).execute()
        logger.info("Image generated successfully :: image_id=%s", res.data[0].get("id"))
        return res.data[0]
    except Exception as e:
        logger.error("Failed to generate image :: project=%s :: %s", project_id, format_error_stack(e))
        raise


def _try_stability(prompt: str) -> str | None:
    """Call Stability AI API. Returns URL/base64 string or None on failure."""
    try:
        logger.info("Calling Stability AI API")
        resp = httpx.post(
            "https://api.stability.ai/v2beta/stable-image/generate/sd3",
            headers={"Authorization": f"Bearer {IMAGE_API_KEY}", "Accept": "application/json"},
            files={"none": ""},
            data={"prompt": prompt, "output_format": "png"},
            timeout=60,
        )
        if resp.status_code == 200:
            b64 = resp.json().get("image")
            if b64:
                logger.info("Stability AI returned image successfully")
                return f"data:image/png;base64,{b64}"
        logger.warning("Stability AI returned status=%d", resp.status_code)
    except Exception as e:
        logger.error("Stability AI API call failed :: %s", format_error_stack(e))
    return None


def _mock_image(prompt: str) -> str:
    """Generate a simple placeholder image and return as data URI."""
    img = Image.new("RGB", (512, 512), color=(45, 45, 60))
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


def analyze_image_with_gemini(image_id: str, question: str = "Describe this image in detail.") -> str:
    """Use Gemini to analyze a stored image."""
    try:
        logger.info("Analyzing image :: image_id=%s", image_id)
        res = supabase.table("images").select("*").eq("id", image_id).execute()
        if not res.data:
            logger.warning("Image not found :: image_id=%s", image_id)
            return "Image not found."

        image_data = res.data[0]
        image_url = image_data["image_url"]

        if not GEMINI_API_KEY:
            logger.warning("Gemini API key not configured :: returning mock analysis")
            return "[Gemini API key not configured] Mock analysis: This is an AI-generated image."

        # Decode base64 data URI
        if image_url.startswith("data:image"):
            b64_str = image_url.split(",", 1)[1]
            image_bytes = base64.b64decode(b64_str)
        else:
            resp = httpx.get(image_url, timeout=30)
            image_bytes = resp.content

        client = genai.Client(api_key=GEMINI_API_KEY)

        logger.info("Calling Gemini API for image analysis :: image_id=%s", image_id)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=[
                {
                    "parts": [
                        {"text": question},
                        {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(image_bytes).decode()}},
                    ]
                }
            ],
        )

        analysis = response.text

        # Store the analysis back
        supabase.table("images").update({"analysis": analysis}).eq("id", image_id).execute()
        logger.info("Image analysis completed :: image_id=%s", image_id)

        return analysis
    except Exception as e:
        logger.error("Failed to analyze image :: image_id=%s :: %s", image_id, format_error_stack(e))
        raise
