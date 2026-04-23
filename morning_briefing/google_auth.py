import json
import os
import tempfile

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/documents.readonly",
]


def get_credentials() -> Credentials:
    creds = None

    token_json = os.environ.get("GOOGLE_TOKEN_JSON")
    if token_json:
        creds = Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)
    elif os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        # Persist refreshed token locally (skipped in CI where GOOGLE_TOKEN_JSON is set)
        if not os.environ.get("GOOGLE_TOKEN_JSON"):
            with open("token.json", "w") as f:
                f.write(creds.to_json())
        return creds

    # Interactive OAuth flow — only runs on first local setup
    client_secret_json = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if client_secret_json:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write(client_secret_json)
            secret_file = f.name
    else:
        secret_file = "credentials.json"

    flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
    creds = flow.run_local_server(port=0)
    with open("token.json", "w") as f:
        f.write(creds.to_json())

    print("token.json written. Copy its contents into the GOOGLE_TOKEN_JSON secret for CI.")
    return creds
