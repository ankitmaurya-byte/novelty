"""Chat service: Claude with tools for memory, image generation, and image analysis."""

import json
import anthropic

from app.config import ANTHROPIC_API_KEY
from app.database import supabase
from app.services.memory_service import (
    save_memory,
    search_memories,
    format_memories_for_context,
    get_memories_by_category,
)
from app.services.image_service import generate_image, analyze_image_with_gemini
from app.logger import get_logger, format_error_stack

logger = get_logger("services.chat")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ---- Tool definitions for Claude ----

TOOLS = [
    {
        "name": "save_memory",
        "description": (
            "Save a piece of knowledge to the project's memory. Use this to persist important "
            "facts, decisions, goals, requirements, or insights about the project so they can be "
            "recalled in future conversations."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Category: goal, decision, reference, insight, requirement, or any relevant label.",
                },
                "key": {
                    "type": "string",
                    "description": "Short identifier for this memory entry (e.g. 'primary_audience', 'tech_stack').",
                },
                "content": {
                    "type": "string",
                    "description": "The content to remember.",
                },
            },
            "required": ["category", "key", "content"],
        },
    },
    {
        "name": "search_memory",
        "description": (
            "Search the project's memory for relevant information. Use this before answering "
            "questions about the project to check if relevant knowledge has been stored."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keyword(s) to search for in project memory.",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_memory_by_category",
        "description": "Retrieve all memory entries for a specific category (e.g. 'goal', 'decision', 'requirement').",
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "The category to filter by.",
                },
            },
            "required": ["category"],
        },
    },
    {
        "name": "generate_image",
        "description": (
            "Generate an image based on a text prompt. Use this when the user asks you to create, "
            "generate, or draw an image."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Detailed text description of the image to generate.",
                },
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "analyze_image",
        "description": (
            "Analyze a project image using Gemini vision. Use this when the user asks about "
            "a specific image or wants it described/analyzed."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "image_id": {
                    "type": "string",
                    "description": "The UUID of the image to analyze.",
                },
                "question": {
                    "type": "string",
                    "description": "The question or instruction for analyzing the image.",
                },
            },
            "required": ["image_id"],
        },
    },
]

SYSTEM_PROMPT = """You are Novelty, an AI project assistant. You help users plan, discuss, and manage their projects.

**Key behaviors:**
1. ALWAYS check project memory first (using search_memory) before answering questions about the project — there may be stored knowledge from previous conversations.
2. When you learn important facts about the project (goals, decisions, requirements, tech choices, etc.), save them to memory using save_memory so they persist across conversations.
3. You can generate images when asked — use the generate_image tool.
4. You can analyze existing project images using the analyze_image tool with Gemini.
5. Be helpful, organized, and proactive about capturing project knowledge.

{memory_context}
"""


def _get_system_prompt(project_id: str) -> str:
    memory_ctx = format_memories_for_context(project_id)
    return SYSTEM_PROMPT.format(memory_context=memory_ctx)


def _load_conversation_history(conversation_id: str) -> list[dict]:
    """Load message history from DB and convert to Claude message format."""
    try:
        res = (
            supabase.table("messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .order("created_at")
            .execute()
        )
        messages = []
        for msg in res.data:
            if msg["role"] in ("user", "assistant"):
                messages.append({"role": msg["role"], "content": msg["content"]})
        return messages
    except Exception as e:
        logger.error("Failed to load conversation history :: conversation=%s :: %s", conversation_id, format_error_stack(e))
        raise


def _save_message(conversation_id: str, role: str, content: str, tool_use: dict | None = None, tool_result: dict | None = None):
    try:
        data = {
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
        }
        if tool_use:
            data["tool_use"] = tool_use
        if tool_result:
            data["tool_result"] = tool_result
        supabase.table("messages").insert(data).execute()
    except Exception as e:
        logger.error("Failed to save message :: conversation=%s :: role=%s :: %s", conversation_id, role, format_error_stack(e))
        raise


def _ensure_conversation(project_id: str, conversation_id: str | None) -> str:
    """Return existing conversation_id or create a new one."""
    if conversation_id:
        return conversation_id
    try:
        res = supabase.table("conversations").insert({
            "project_id": project_id,
            "title": "New conversation",
        }).execute()
        return res.data[0]["id"]
    except Exception as e:
        logger.error("Failed to create conversation :: project=%s :: %s", project_id, format_error_stack(e))
        raise


def _handle_tool_call(tool_name: str, tool_input: dict, project_id: str, conversation_id: str) -> str:
    """Execute a tool and return the result as a string."""
    try:
        logger.info("Executing tool :: tool=%s :: project=%s", tool_name, project_id)

        if tool_name == "save_memory":
            result = save_memory(
                project_id=project_id,
                category=tool_input["category"],
                key=tool_input["key"],
                content=tool_input["content"],
                source="assistant",
            )
            return json.dumps({"status": "saved", "id": result["id"], "key": result["key"]})

        elif tool_name == "search_memory":
            results = search_memories(project_id, tool_input["query"])
            if not results:
                return json.dumps({"results": [], "message": "No matching memories found."})
            return json.dumps({"results": [{"category": r["category"], "key": r["key"], "content": r["content"]} for r in results]})

        elif tool_name == "get_memory_by_category":
            results = get_memories_by_category(project_id, tool_input["category"])
            return json.dumps({"results": [{"key": r["key"], "content": r["content"]} for r in results]})

        elif tool_name == "generate_image":
            result = generate_image(tool_input["prompt"], project_id, conversation_id)
            return json.dumps({"status": "generated", "image_id": result["id"], "prompt": result["prompt"]})

        elif tool_name == "analyze_image":
            question = tool_input.get("question", "Describe this image in detail.")
            analysis = analyze_image_with_gemini(tool_input["image_id"], question)
            return json.dumps({"analysis": analysis})

        logger.warning("Unknown tool called :: tool=%s", tool_name)
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    except Exception as e:
        logger.error("Tool execution failed :: tool=%s :: project=%s :: %s", tool_name, project_id, format_error_stack(e))
        return json.dumps({"error": f"Tool '{tool_name}' failed: {str(e)}"})


def chat(project_id: str, message: str, conversation_id: str | None = None) -> dict:
    """
    Send a message in a project conversation. Handles tool use loop.
    Returns {conversation_id, response, tool_calls}.
    """
    try:
        logger.info("Chat request :: project=%s :: conversation=%s", project_id, conversation_id)
        conversation_id = _ensure_conversation(project_id, conversation_id)

        # Save user message
        _save_message(conversation_id, "user", message)

        # Build messages
        history = _load_conversation_history(conversation_id)
        system = _get_system_prompt(project_id)

        tool_calls_log = []

        # Tool use loop (max 5 iterations to prevent runaway)
        for iteration in range(5):
            logger.info("Claude API call :: conversation=%s :: iteration=%d", conversation_id, iteration + 1)
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=system,
                tools=TOOLS,
                messages=history,
            )

            # Check if Claude wants to use tools
            if response.stop_reason == "tool_use":
                # Build assistant message content blocks
                assistant_content = []
                for block in response.content:
                    if block.type == "text":
                        assistant_content.append({"type": "text", "text": block.text})
                    elif block.type == "tool_use":
                        assistant_content.append({
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        })

                history.append({"role": "assistant", "content": assistant_content})

                # Execute each tool and build tool results
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result_str = _handle_tool_call(block.name, block.input, project_id, conversation_id)
                        tool_calls_log.append({
                            "tool": block.name,
                            "input": block.input,
                            "result": json.loads(result_str),
                        })
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result_str,
                        })

                history.append({"role": "user", "content": tool_results})
                continue

            # No more tool calls — extract final text
            final_text = ""
            for block in response.content:
                if block.type == "text":
                    final_text += block.text

            # Save assistant response
            _save_message(
                conversation_id, "assistant", final_text,
                tool_use={"calls": tool_calls_log} if tool_calls_log else None,
            )

            # Update conversation title from first message if it's still default
            try:
                conv = supabase.table("conversations").select("title").eq("id", conversation_id).execute()
                if conv.data and conv.data[0].get("title") == "New conversation":
                    short_title = message[:60] + ("..." if len(message) > 60 else "")
                    supabase.table("conversations").update({"title": short_title}).eq("id", conversation_id).execute()
            except Exception as e:
                logger.warning("Failed to update conversation title :: conversation=%s :: %s", conversation_id, format_error_stack(e))

            logger.info("Chat response generated :: conversation=%s :: tool_calls=%d", conversation_id, len(tool_calls_log))
            return {
                "conversation_id": conversation_id,
                "response": final_text,
                "tool_calls": tool_calls_log if tool_calls_log else None,
            }

        # Fallback if loop exhausted
        logger.warning("Tool use loop exhausted :: conversation=%s :: iterations=5", conversation_id)
        return {
            "conversation_id": conversation_id,
            "response": "I encountered an issue processing your request. Please try again.",
            "tool_calls": tool_calls_log,
        }

    except Exception as e:
        logger.error("Chat failed :: project=%s :: conversation=%s :: %s", project_id, conversation_id, format_error_stack(e))
        raise
