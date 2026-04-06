"""Memory service used by Claude tools to read/write project memory."""

from app.database import supabase
from app.logger import get_logger, format_error_stack

logger = get_logger("services.memory")


def save_memory(project_id: str, category: str, key: str, content: str, source: str = "assistant") -> dict:
    """Save or update a memory entry for a project."""
    try:
        data = {
            "project_id": project_id,
            "category": category,
            "key": key,
            "content": content,
            "source": source,
        }
        logger.info("Saving memory :: project=%s :: category=%s :: key=%s", project_id, category, key)
        res = supabase.table("project_memory").upsert(
            data, on_conflict="project_id,category,key"
        ).execute()
        return res.data[0]
    except Exception as e:
        logger.error("Failed to save memory :: project=%s :: category=%s :: key=%s :: %s", project_id, category, key, format_error_stack(e))
        raise


def get_all_memories(project_id: str) -> list[dict]:
    """Get all memory entries for a project."""
    try:
        res = (
            supabase.table("project_memory")
            .select("*")
            .eq("project_id", project_id)
            .order("category")
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to get all memories :: project=%s :: %s", project_id, format_error_stack(e))
        raise


def search_memories(project_id: str, query: str) -> list[dict]:
    """Search memory by keyword."""
    try:
        res = (
            supabase.table("project_memory")
            .select("*")
            .eq("project_id", project_id)
            .ilike("content", f"%{query}%")
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to search memories :: project=%s :: query=%s :: %s", project_id, query, format_error_stack(e))
        raise


def get_memories_by_category(project_id: str, category: str) -> list[dict]:
    """Get memories filtered by category."""
    try:
        res = (
            supabase.table("project_memory")
            .select("*")
            .eq("project_id", project_id)
            .eq("category", category)
            .execute()
        )
        return res.data
    except Exception as e:
        logger.error("Failed to get memories by category :: project=%s :: category=%s :: %s", project_id, category, format_error_stack(e))
        raise


def format_memories_for_context(project_id: str) -> str:
    """Format all project memories into a context string for Claude."""
    try:
        memories = get_all_memories(project_id)
        if not memories:
            return "No project memories found."

        grouped: dict[str, list[dict]] = {}
        for m in memories:
            grouped.setdefault(m["category"], []).append(m)

        lines = ["## Project Memory\n"]
        for category, items in sorted(grouped.items()):
            lines.append(f"### {category.title()}")
            for item in items:
                lines.append(f"- **{item['key']}**: {item['content']}")
            lines.append("")

        return "\n".join(lines)
    except Exception as e:
        logger.error("Failed to format memories for context :: project=%s :: %s", project_id, format_error_stack(e))
        return "Error loading project memories."
