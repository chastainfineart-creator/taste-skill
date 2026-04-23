import os

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


def post_message(text: str) -> None:
    token = os.environ.get("SLACK_BOT_TOKEN", "")
    channel = os.environ.get("SLACK_CHANNEL", "#morning-briefing")

    if not token:
        raise RuntimeError("SLACK_BOT_TOKEN is not set")

    client = WebClient(token=token)
    try:
        client.chat_postMessage(channel=channel, text=text, mrkdwn=True)
    except SlackApiError as e:
        raise RuntimeError(f"Slack error: {e.response['error']}") from e
