from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ---- Projects ----

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "active"


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime


# ---- Briefs ----

class BriefCreate(BaseModel):
    title: str
    description: Optional[str] = None
    goals: Optional[list[str]] = None
    target_audience: Optional[str] = None
    reference_links: Optional[list[str]] = None
    constraints: Optional[str] = None
    tags: Optional[list[str]] = None


class BriefUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    goals: Optional[list[str]] = None
    target_audience: Optional[str] = None
    reference_links: Optional[list[str]] = None
    constraints: Optional[str] = None
    tags: Optional[list[str]] = None


class BriefOut(BaseModel):
    id: str
    project_id: str
    title: str
    description: Optional[str]
    goals: Optional[list[str]]
    target_audience: Optional[str]
    reference_links: Optional[list[str]]
    constraints: Optional[str]
    tags: Optional[list[str]]
    created_at: datetime
    updated_at: datetime


# ---- Conversations ----

class ConversationCreate(BaseModel):
    title: Optional[str] = None


class ConversationOut(BaseModel):
    id: str
    project_id: str
    title: Optional[str]
    created_at: datetime
    updated_at: datetime


# ---- Messages ----

class MessageCreate(BaseModel):
    content: str


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    tool_use: Optional[dict] = None
    tool_result: Optional[dict] = None
    created_at: datetime


# ---- Chat ----

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    tool_calls: Optional[list[dict]] = None


# ---- Images ----

class ImageGenerateRequest(BaseModel):
    prompt: str
    conversation_id: Optional[str] = None


class ImageOut(BaseModel):
    id: str
    project_id: str
    conversation_id: Optional[str]
    prompt: str
    image_url: str
    analysis: Optional[str]
    metadata: Optional[dict]
    created_at: datetime


class ImageAnalyzeRequest(BaseModel):
    image_id: str
    question: Optional[str] = "Describe this image in detail."


# ---- Memory ----

class MemoryCreate(BaseModel):
    category: str
    key: str
    content: str
    source: Optional[str] = "user"


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    category: Optional[str] = None


class MemoryOut(BaseModel):
    id: str
    project_id: str
    category: str
    key: str
    content: str
    source: Optional[str]
    created_at: datetime
    updated_at: datetime


# ---- Agent Jobs ----

class AgentJobOut(BaseModel):
    id: str
    project_id: str
    job_type: str
    status: str
    result: Optional[dict]
    error: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
