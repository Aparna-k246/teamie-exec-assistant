import json
from datetime import datetime
from zoneinfo import ZoneInfo
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, LLM_MODEL, TIMEZONE
from app import calendar_tools, gmail_tools, memory

client = genai.Client(api_key=GEMINI_API_KEY)

TOOLS = [
    calendar_tools.list_events,
    calendar_tools.create_event,
    calendar_tools.update_event,
    calendar_tools.delete_event,
    gmail_tools.search_emails,
    gmail_tools.read_email,
    gmail_tools.send_email,
    gmail_tools.update_email_labels,
    gmail_tools.trash_email,
]


def _extract_and_store_memories(user_msg: str, assistant_msg: str) -> None:
    """Lightweight post-turn memory extraction persisted to SQLite."""
    prompt = f"""Extract durable executive-assistant facts from this interaction.
Return ONLY a JSON array of objects with keys: "category", "key", "value".
Allowed categories: person, preference, project, action_item, deadline, context.
If nothing durable is worth saving, return [].

User message: {user_msg}
Assistant response: {assistant_msg}
"""
    try:
        resp = client.models.generate_content(
            model=LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        items = json.loads(resp.text or "[]")
        if isinstance(items, list):
            for item in items:
                if all(k in item for k in ("category", "key", "value")):
                    memory.upsert_memory(
                        category=str(item["category"]),
                        key=str(item["key"]),
                        value=str(item["value"]),
                        source="chat",
                    )
    except Exception:
        pass


def run_chat(user_message: str) -> dict:
    """Execute one chat turn with Gemini tool calling + persistent memory update."""
    now_local = datetime.now(ZoneInfo(TIMEZONE)).isoformat()
    memories_block = memory.format_memories_for_prompt(limit=25)
    recent_chat = memory.get_recent_chat(limit=10)

    system_instruction = f"""You are a proactive, concise Executive Assistant connected to the user's Google Calendar and Gmail.
Current local time ({TIMEZONE}): {now_local}

Known persistent memories about the user, people, projects, and deadlines:
{memories_block}

Rules:
- Use the provided Calendar and Gmail tools to perform CRUD operations when asked.
- Always confirm key details (event title, date/time, recipient, subject) in your reply.
- Reference saved memory when helpful.
"""

    history_lines = [f"{m['role'].upper()}: {m['content']}" for m in recent_chat]
    conversation_prompt = (
        "\n".join(history_lines) + f"\nUSER: {user_message}" if history_lines else user_message
    )

    chat = client.chats.create(
        model=LLM_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=TOOLS,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=False),
        ),
    )

    response = chat.send_message(conversation_prompt)
    reply = response.text or "Done."

    memory.save_chat_message("user", user_message)
    memory.save_chat_message("assistant", reply)
    _extract_and_store_memories(user_message, reply)

    return {
        "reply": reply,
        "memories": memory.get_memories(limit=25),
    }
