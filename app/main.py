from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.routers import projects, chat, images, memory, agents
from app.logger import get_logger, format_error_stack

logger = get_logger("main")

app = FastAPI(
    title="Novelty - AI Project Assistant",
    description="Chat, generate images, and organize project knowledge using AI agents.",
    version="1.0.0",
)

app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(images.router, prefix="/api/images", tags=["Images"])
app.include_router(memory.router, prefix="/api/memory", tags=["Memory"])
app.include_router(agents.router, prefix="/api/agents", tags=["Agents"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_stack = format_error_stack(exc)
    logger.error("Unhandled error :: %s %s :: %s", request.method, request.url.path, error_stack)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)},
    )


@app.get("/")
def root():
    return {"name": "Novelty", "status": "running"}
