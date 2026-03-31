from fastapi import FastAPI
from app.routers import projects, chat, images, memory, agents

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


@app.get("/")
def root():
    return {"name": "Novelty", "status": "running"}
