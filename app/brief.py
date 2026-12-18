from datetime import datetime, time
from zoneinfo import ZoneInfo
from google import genai

from app.config import GEMINI_API_KEY, LLM_MODEL, TIMEZONE, USER_EMAIL
from app import calendar_tools, gmail_tools, memory

client = genai.Client(api_key=GEMINI_API_KEY)


def generate_and_send_morning_brief(send_email_copy: bool = True) -> dict:
    """Compile today's meetings + priority emails + memory into a 9:00 AM brief."""
    tz = ZoneInfo(TIMEZONE)
    now = datetime.now(tz)
    start_of_day = datetime.combine(now.date(), time.min, tzinfo=tz).isoformat()
    end_of_day = datetime.combine(now.date(), time.max, tzinfo=tz).isoformat()

    events = calendar_tools.list_events(
        max_results=20,
        time_min_iso=start_of_day,
        time_max_iso=end_of_day,
    )
    emails = gmail_tools.search_emails(query="in:inbox is:unread", max_results=10)
    if not emails:
        emails = gmail_tools.search_emails(query="in:inbox", max_results=5)

    memories_block = memory.format_memories_for_prompt(limit=20)

    prompt = f"""Create a crisp, executive 9:00 AM Morning Brief for {now.strftime('%A, %B %d, %Y')}.

Today's Calendar Events:
{events}

Recent / Unread Inbox Emails:
{emails}

Relevant Persistent Memory:
{memories_block}

Format with 3 short sections:
1. Today's Schedule (highlight key meetings & prep notes)
2. Priority Emails (sender, subject, action needed)
3. Suggested Focus & Follow-Ups
"""
    resp = client.models.generate_content(model=LLM_MODEL, contents=prompt)
    brief_text = resp.text or "No brief generated."

    sent_to = ""
    if send_email_copy and USER_EMAIL:
        gmail_tools.send_email(
            to=USER_EMAIL,
            subject=f"Morning Brief - {now.strftime('%b %d, %Y')}",
            body=brief_text,
        )
        sent_to = USER_EMAIL

    memory.save_brief(brief_text, sent_to=sent_to)
    return {"brief": brief_text, "sent_to": sent_to, "events_count": len(events), "emails_count": len(emails)}
