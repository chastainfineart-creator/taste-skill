#!/usr/bin/env python3
"""Morning briefing agent — fetches calendar, Gmail, and Google Docs context,
then posts a daily Slack summary via Claude."""

import argparse
import os
from datetime import datetime

import anthropic
import pytz
from dotenv import load_dotenv

from calendar_client import get_upcoming_events
from docs_client import get_doc_content
from gmail_client import get_bill_emails, get_recent_emails
from google_auth import get_credentials
from slack_client import post_message

load_dotenv()

_PROMPT = """\
You are my morning briefing agent. It's 6am CST on {date}.
Write a concise Slack message (use Slack markdown: *bold*, not **bold**)
with these sections:

📅 *Next 72 Hours*
Highlight notable calendar events. Skip routine stuff. Flag anything
that needs prep.

💰 *Bills This Week*
Scan the emails below for bills, invoices, or payment notices. For each
one due within the next 7 days, report: payee, amount, due date, and
account/card if mentioned. If a bill email looks like a payment
confirmation (already paid), note it separately as "paid" rather than
"due." If you see a bill with an unusual amount compared to a typical
charge, flag it. If no bills appear to be due this week, say so
explicitly — don't fabricate entries.

✅ *Today's Focus*
Three to five to-dos. Pull from my goals context. Prioritize
outreach and portfolio work. Be specific — "email Gallery X about
the November show" not "do outreach."

📧 *Needs Your Attention*
Any emails from the last 48h that look important and unanswered.
Skip newsletters and promotions.

Keep the whole message under 300 words. No preamble, no sign-off.

---
CALENDAR EVENTS:
{calendar}

BILL-RELATED EMAILS:
{bills}

RECENT EMAILS:
{recent}

GOALS AND CONTEXT:
{context}\
"""


def _fmt_events(events: list[dict]) -> str:
    if not events:
        return "No upcoming events."
    lines = []
    for e in events:
        line = f"- {e['start']} | {e['summary']}"
        if e["location"]:
            line += f" @ {e['location']}"
        if e["description"]:
            line += f"\n  {e['description']}"
        lines.append(line)
    return "\n".join(lines)


def _fmt_bill_emails(emails: list[dict]) -> str:
    if not emails:
        return "No bill-related emails found."
    parts = []
    for e in emails:
        body = e.get("body") or e.get("snippet", "")
        parts.append(
            f"From: {e['from']}\n"
            f"Subject: {e['subject']}\n"
            f"Date: {e['date']}\n"
            f"Content: {body[:500]}\n"
        )
    return "\n".join(parts)


def _fmt_recent_emails(emails: list[dict]) -> str:
    if not emails:
        return "No recent emails."
    parts = []
    for e in emails:
        parts.append(
            f"From: {e['from']}\n"
            f"Subject: {e['subject']}\n"
            f"Date: {e['date']}\n"
            f"Snippet: {e['snippet']}\n"
        )
    return "\n".join(parts)


def run_briefing(dry_run: bool = False) -> str:
    creds = get_credentials()

    cst = pytz.timezone("America/Chicago")
    today = datetime.now(cst).strftime("%A, %B %-d, %Y")

    print("Fetching calendar events...")
    events = get_upcoming_events(creds)

    print("Fetching bill-related emails...")
    bills = get_bill_emails(creds)

    print("Fetching recent emails...")
    recent = get_recent_emails(creds)

    print("Fetching agent context doc...")
    context = get_doc_content(creds)

    prompt = _PROMPT.format(
        date=today,
        calendar=_fmt_events(events),
        bills=_fmt_bill_emails(bills),
        recent=_fmt_recent_emails(recent),
        context=context,
    )

    print("Calling Claude...")
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    briefing = response.content[0].text

    if dry_run:
        print("\n--- BRIEFING (dry run — not posted to Slack) ---\n")
        print(briefing)
        print("\n--- END ---\n")
    else:
        print("Posting to Slack...")
        post_message(briefing)
        print("Done.")

    return briefing


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Morning briefing agent")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the briefing without posting to Slack",
    )
    args = parser.parse_args()
    run_briefing(dry_run=args.dry_run)
