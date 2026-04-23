import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

_MAX_CHARS = 3000


def get_doc_content(creds: Credentials) -> str:
    doc_id = os.environ.get("AGENT_CONTEXT_DOC_ID", "")
    if not doc_id:
        return "(Agent Context doc not configured — set AGENT_CONTEXT_DOC_ID)"

    service = build("docs", "v1", credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    parts: list[str] = []
    for elem in doc.get("body", {}).get("content", []):
        paragraph = elem.get("paragraph")
        if not paragraph:
            continue
        for pe in paragraph.get("elements", []):
            text_run = pe.get("textRun")
            if text_run:
                parts.append(text_run.get("content", ""))

    return "".join(parts)[:_MAX_CHARS]
