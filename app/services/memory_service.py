"""Memory service used by Claude tools to read/write project memory."""

from app.database import supabase


def save_memory(project_id: str, category: str, key: str, content: str, source: str = "assistant") -> dict:
    """Save or update a memory entry for a project."""
    data = {
        "project_id": project_id,
        "category": category,
        "key": key,
        "content": content,
        "source": source,
    }
    res = supabase.table("project_memory").upsert(
        data, on_conflict="project_id,category,key"
    ).execute()
    return res.data[0]


def get_all_memories(project_id: str) -> list[dict]:
    """Get all memory entries for a project."""
    res = (
        supabase.table("project_memory")
        .select("*")
        .eq("project_id", project_id)
        .order("category")
        .execute()
    )
    return res.data


def search_memories(project_id: str, query: str) -> list[dict]:
    """Search memory by keyword."""
    res = (
        supabase.table("project_memory")
        .select("*")
        .eq("project_id", project_id)
        .ilike("content", f"%{query}%")
        .execute()
    )
    return res.data


def get_memories_by_category(project_id: str, category: str) -> list[dict]:
    """Get memories filtered by category."""
    res = (
        supabase.table("project_memory")
        .select("*")
        .eq("project_id", project_id)
        .eq("category", category)
        .execute()
    )
    return res.data


def format_memories_for_context(project_id: str) -> str:
    """Format all project memories into a context string for Claude."""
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
