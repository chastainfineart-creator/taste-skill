from datetime import datetime, timedelta, timezone

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


def get_upcoming_events(creds: Credentials, hours: int = 72) -> list[dict]:
    service = build("calendar", "v3", credentials=creds)

    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=hours)

    result = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=20,
    ).execute()

    events = []
    for e in result.get("items", []):
        start = e.get("start", {})
        end_time = e.get("end", {})
        events.append({
            "summary": e.get("summary", "(no title)"),
            "start": start.get("dateTime", start.get("date", "")),
            "end": end_time.get("dateTime", end_time.get("date", "")),
            "location": e.get("location", ""),
            "description": (e.get("description") or "")[:300],
        })
    return events
