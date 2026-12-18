from datetime import datetime, timedelta, timezone
from typing import Optional
from app.google_auth import get_calendar_service


def list_events(
    max_results: int = 10,
    time_min_iso: Optional[str] = None,
    time_max_iso: Optional[str] = None,
) -> list[dict]:
    """List upcoming Google Calendar events."""
    service = get_calendar_service()
    now = datetime.now(timezone.utc)
    if not time_min_iso:
        time_min_iso = now.isoformat()
    if not time_max_iso:
        time_max_iso = (now + timedelta(days=7)).isoformat()

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=time_min_iso,
            timeMax=time_max_iso,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    items = events_result.get("items", [])
    return [
        {
            "id": e.get("id"),
            "summary": e.get("summary", "(No title)"),
            "start": e.get("start", {}).get("dateTime") or e.get("start", {}).get("date"),
            "end": e.get("end", {}).get("dateTime") or e.get("end", {}).get("date"),
            "description": e.get("description", ""),
            "location": e.get("location", ""),
            "attendees": [a.get("email") for a in e.get("attendees", [])],
        }
        for e in items
    ]


def create_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    description: str = "",
    location: str = "",
    attendees: Optional[list[str]] = None,
    tz: str = "Asia/Kolkata",
) -> dict:
    """Create a new Google Calendar event."""
    service = get_calendar_service()
    body = {
        "summary": summary,
        "description": description,
        "location": location,
        "start": {"dateTime": start_iso, "timeZone": tz},
        "end": {"dateTime": end_iso, "timeZone": tz},
    }
    if attendees:
        body["attendees"] = [{"email": email} for email in attendees]

    created = service.events().insert(calendarId="primary", body=body).execute()
    return {
        "status": "created",
        "id": created.get("id"),
        "summary": created.get("summary"),
        "htmlLink": created.get("htmlLink"),
    }


def update_event(
    event_id: str,
    summary: Optional[str] = None,
    start_iso: Optional[str] = None,
    end_iso: Optional[str] = None,
    description: Optional[str] = None,
    location: Optional[str] = None,
    tz: str = "Asia/Kolkata",
) -> dict:
    """Update an existing Google Calendar event by event_id."""
    service = get_calendar_service()
    patch_body: dict = {}
    if summary is not None:
        patch_body["summary"] = summary
    if description is not None:
        patch_body["description"] = description
    if location is not None:
        patch_body["location"] = location
    if start_iso is not None:
        patch_body["start"] = {"dateTime": start_iso, "timeZone": tz}
    if end_iso is not None:
        patch_body["end"] = {"dateTime": end_iso, "timeZone": tz}

    updated = (
        service.events()
        .patch(calendarId="primary", eventId=event_id, body=patch_body)
        .execute()
    )
    return {
        "status": "updated",
        "id": updated.get("id"),
        "summary": updated.get("summary"),
        "start": updated.get("start"),
        "end": updated.get("end"),
    }


def delete_event(event_id: str) -> dict:
    """Delete a Google Calendar event by event_id."""
    service = get_calendar_service()
    service.events().delete(calendarId="primary", eventId=event_id).execute()
    return {"status": "deleted", "id": event_id}
