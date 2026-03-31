"""Background agent that organizes project data into structured memory."""

import json
import threading

import anthropic

from app.config import ANTHROPIC_API_KEY
from app.database import supabase
from app.services.memory_service import save_memory

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def _gather_project_data(project_id: str) -> dict:
    """Collect all project data: brief, conversations, images, existing memory."""
    project = supabase.table("projects").select("*").eq("id", project_id).execute().data
    brief = supabase.table("project_briefs").select("*").eq("project_id", project_id).execute().data
    conversations = supabase.table("conversations").select("*").eq("project_id", project_id).execute().data

    # Get messages for each conversation
    all_messages = []
    for conv in conversations:
        msgs = (
            supabase.table("messages")
            .select("role, content, created_at")
            .eq("conversation_id", conv["id"])
            .order("created_at")
            .execute()
        )
        all_messages.append({
            "conversation_title": conv.get("title", "Untitled"),
            "messages": msgs.data,
        })

    images = supabase.table("images").select("prompt, analysis, created_at").eq("project_id", project_id).execute().data
    memory = supabase.table("project_memory").select("*").eq("project_id", project_id).execute().data

    return {
        "project": project[0] if project else {},
        "brief": brief[0] if brief else {},
        "conversations": all_messages,
        "images": images,
        "existing_memory": memory,
    }


AGENT_PROMPT = """You are a knowledge organizer agent. Your job is to analyze ALL the project data below and extract/organize important knowledge into structured memory entries.

For each piece of knowledge you identify, output a JSON object on its own line with this format:
{{"category": "...", "key": "...", "content": "..."}}

Categories to use:
- **goal**: Project goals and objectives
- **decision**: Key decisions that have been made
- **requirement**: Technical or business requirements
- **reference**: Important links, resources, or references
- **insight**: Learnings, user feedback, or analytical insights
- **context**: Background information, stakeholder info, constraints
- **task**: Action items or next steps identified

Rules:
- Extract ALL meaningful knowledge, not just summaries
- Use descriptive keys (e.g. "primary_tech_stack", "target_launch_date")
- Content should be concise but complete
- Do not duplicate existing memory entries (listed below)
- Output ONLY the JSON lines, no other text

--- PROJECT DATA ---
{project_data}

--- EXISTING MEMORY (do not duplicate) ---
{existing_memory}
"""


def _run_agent(project_id: str, job_id: str):
    """Background thread: runs the organizer agent and stores results."""
    try:
        # Update job status to running
        supabase.table("agent_jobs").update({
            "status": "running",
            "started_at": "now()",
        }).eq("id", job_id).execute()

        # Gather data
        data = _gather_project_data(project_id)

        existing_memory_str = json.dumps(
            [{"category": m["category"], "key": m["key"], "content": m["content"]} for m in data["existing_memory"]],
            indent=2,
        )

        prompt = AGENT_PROMPT.format(
            project_data=json.dumps(data, indent=2, default=str),
            existing_memory=existing_memory_str,
        )

        # Call Claude
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )

        text = ""
        for block in response.content:
            if block.type == "text":
                text += block.text

        # Parse and save memory entries
        saved = []
        for line in text.strip().split("\n"):
            line = line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                entry = json.loads(line)
                if all(k in entry for k in ("category", "key", "content")):
                    save_memory(project_id, entry["category"], entry["key"], entry["content"], source="agent")
                    saved.append(entry)
            except json.JSONDecodeError:
                continue

        # Mark job completed
        supabase.table("agent_jobs").update({
            "status": "completed",
            "completed_at": "now()",
            "result": {"memories_saved": len(saved), "entries": saved},
        }).eq("id", job_id).execute()

    except Exception as e:
        supabase.table("agent_jobs").update({
            "status": "failed",
            "completed_at": "now()",
            "error": str(e),
        }).eq("id", job_id).execute()


def trigger_organize_agent(project_id: str) -> dict:
    """Create a job and start the background agent."""
    # Create job record
    res = supabase.table("agent_jobs").insert({
        "project_id": project_id,
        "job_type": "organize_memory",
        "status": "pending",
    }).execute()
    job = res.data[0]

    # Start background thread
    thread = threading.Thread(target=_run_agent, args=(project_id, job["id"]), daemon=True)
    thread.start()

    return job


def get_job_status(job_id: str) -> dict | None:
    res = supabase.table("agent_jobs").select("*").eq("id", job_id).execute()
    return res.data[0] if res.data else None
