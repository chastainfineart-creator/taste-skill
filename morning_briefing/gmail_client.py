import base64
from typing import Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

_BILL_QUERY = (
    "newer_than:10d ("
    "subject:(bill OR invoice OR statement OR payment OR due OR autopay) "
    "OR from:(billing OR noreply OR statements OR invoicing)"
    ") OR label:bills"
)

_RECENT_QUERY = "newer_than:2d -category:promotions -category:social"


def _decode_body(message: dict) -> str:
    payload = message.get("payload", {})

    def _extract(part: dict) -> str:
        mime = part.get("mimeType", "")
        if mime == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        elif mime.startswith("multipart/"):
            for sub in part.get("parts", []):
                text = _extract(sub)
                if text:
                    return text
        return ""

    return _extract(payload)[:2000]


def _headers(message: dict) -> dict[str, str]:
    return {
        h["name"]: h["value"]
        for h in message.get("payload", {}).get("headers", [])
    }


def _fetch_messages(service: Any, query: str, max_results: int, full: bool) -> list[dict]:
    result = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()
    msgs = result.get("messages", [])
    fmt = "full" if full else "metadata"
    meta_headers = None if full else ["Subject", "From", "Date"]

    out = []
    for m in msgs:
        kwargs: dict = dict(userId="me", id=m["id"], format=fmt)
        if meta_headers:
            kwargs["metadataHeaders"] = meta_headers
        full_msg = service.users().messages().get(**kwargs).execute()
        h = _headers(full_msg)
        entry: dict = {
            "subject": h.get("Subject", "(no subject)"),
            "from": h.get("From", ""),
            "date": h.get("Date", ""),
            "snippet": full_msg.get("snippet", ""),
        }
        if full:
            entry["body"] = _decode_body(full_msg)
        out.append(entry)
    return out


def get_bill_emails(creds: Credentials) -> list[dict]:
    service = build("gmail", "v1", credentials=creds)
    return _fetch_messages(service, _BILL_QUERY, max_results=20, full=True)


def get_recent_emails(creds: Credentials) -> list[dict]:
    service = build("gmail", "v1", credentials=creds)
    return _fetch_messages(service, _RECENT_QUERY, max_results=20, full=False)
