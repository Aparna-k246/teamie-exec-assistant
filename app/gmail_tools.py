import base64
from email.mime.text import MIMEText
from typing import Optional
from app.google_auth import get_gmail_service


def _extract_headers(headers: list[dict]) -> dict:
    lookup = {h["name"].lower(): h["value"] for h in headers}
    return {
        "from": lookup.get("from", ""),
        "to": lookup.get("to", ""),
        "subject": lookup.get("subject", "(No subject)"),
        "date": lookup.get("date", ""),
    }


def _extract_body(payload: dict) -> str:
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="ignore")
    return ""


def search_emails(query: str = "in:inbox", max_results: int = 10) -> list[dict]:
    """Search Gmail messages using standard Gmail query syntax."""
    service = get_gmail_service()
    res = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    messages = res.get("messages", [])
    results = []
    for m in messages:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=m["id"], format="metadata", metadataHeaders=["From", "To", "Subject", "Date"])
            .execute()
        )
        headers = _extract_headers(msg.get("payload", {}).get("headers", []))
        results.append(
            {
                "id": msg["id"],
                "threadId": msg.get("threadId"),
                "snippet": msg.get("snippet", ""),
                "labelIds": msg.get("labelIds", []),
                **headers,
            }
        )
    return results


def read_email(message_id: str) -> dict:
    """Read full details and body of a Gmail message."""
    service = get_gmail_service()
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
    payload = msg.get("payload", {})
    headers = _extract_headers(payload.get("headers", []))
    body = _extract_body(payload) or msg.get("snippet", "")
    return {
        "id": msg["id"],
        "threadId": msg.get("threadId"),
        "labelIds": msg.get("labelIds", []),
        **headers,
        "body": body[:4000],
    }


def send_email(to: str, subject: str, body: str, thread_id: Optional[str] = None) -> dict:
    """Send an email via Gmail."""
    service = get_gmail_service()
    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    payload: dict = {"raw": raw}
    if thread_id:
        payload["threadId"] = thread_id

    sent = service.users().messages().send(userId="me", body=payload).execute()
    return {"status": "sent", "id": sent.get("id"), "threadId": sent.get("threadId"), "to": to, "subject": subject}


def update_email_labels(
    message_id: str,
    add_labels: Optional[list[str]] = None,
    remove_labels: Optional[list[str]] = None,
) -> dict:
    """Modify labels on a Gmail message (e.g., UNREAD, STARRED, INBOX)."""
    service = get_gmail_service()
    body = {
        "addLabelIds": add_labels or [],
        "removeLabelIds": remove_labels or [],
    }
    updated = service.users().messages().modify(userId="me", id=message_id, body=body).execute()
    return {"status": "updated", "id": updated.get("id"), "labelIds": updated.get("labelIds", [])}


def trash_email(message_id: str) -> dict:
    """Move a Gmail message to Trash."""
    service = get_gmail_service()
    service.users().messages().trash(userId="me", id=message_id).execute()
    return {"status": "trashed", "id": message_id}
