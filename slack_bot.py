#!/usr/bin/env python3
"""
The Gentleman — Slack Bot

A Slack bot that provides a /polite slash command. It reads recent channel
context, generates polite alternatives via OpenAI structured output, and
presents them as an ephemeral message with "Send" buttons.

Requires:
    SLACK_BOT_TOKEN  — xoxb-... Bot User OAuth Token
    SLACK_APP_TOKEN  — xapp-... App-Level Token (Socket Mode)
    OPENAI_API_KEY   — or configured in ~/.gentleman/config.json
"""

import json
import logging
import os
import sys

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.errors import SlackApiError

from core import (
    SLACK_SYSTEM_PROMPT,
    SLACK_RESPONSE_SCHEMA,
    get_model,
    build_openai_client,
    load_memory,
    build_memory_context,
)

# CLI pretty-print: ANSI colors and separators for human vs AI messages
_USE_COLOR = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
_RESET = "\033[0m" if _USE_COLOR else ""
_DIM = "\033[2m" if _USE_COLOR else ""
_HUMAN_COLOR = "\033[33m" if _USE_COLOR else ""   # yellow/amber
_AI_COLOR = "\033[32m" if _USE_COLOR else ""     # green
_MSG_SEP = "  ─────────────────────────────────────────────────────────────"
_END_SEP = "  ----------------------"

log_level = logging.DEBUG if os.environ.get("GENTLEMAN_SLACK_DEBUG") else logging.INFO
logging.basicConfig(
    level=log_level,
    format="  %(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("gentleman.slack")


def _indent(text: str, prefix: str = "    ") -> str:
    """Indent each line of text."""
    return "\n".join(prefix + line for line in text.splitlines())


def print_user_message(user_id: str, raw_text: str) -> None:
    """Print an incoming /polite (human) message with separation and color."""
    print()
    print(_MSG_SEP)
    print(f"  {_HUMAN_COLOR}You{_RESET} <@{user_id}>")
    print(f"  {_DIM}{raw_text}{_RESET}")
    print()


def print_assistant_message(summary: str = "Sent 3 alternatives and counsel.") -> None:
    """Print the Gentleman's response (AI) with separation and color."""
    print(f"  {_AI_COLOR}The Gentleman{_RESET}")
    print(f"    {_DIM}{summary}{_RESET}")
    print(_END_SEP)
    print()

CHANNEL_HISTORY_LIMIT = 15

bot_token = os.environ.get("SLACK_BOT_TOKEN")
app_token = os.environ.get("SLACK_APP_TOKEN")

if not bot_token:
    print("  SLACK_BOT_TOKEN environment variable is required.")
    print("  See README.md for Slack App setup instructions.")
    sys.exit(1)

if not app_token:
    print("  SLACK_APP_TOKEN environment variable is required (Socket Mode).")
    print("  See README.md for Slack App setup instructions.")
    sys.exit(1)

app = App(token=bot_token)

openai_client, err = build_openai_client()
if err:
    print(f"  OpenAI configuration error: {err}")
    sys.exit(1)

model = get_model()


def fetch_channel_context(client, channel_id):
    """Fetch recent messages from the channel for conversational context."""
    try:
        result = client.conversations_history(
            channel=channel_id,
            limit=CHANNEL_HISTORY_LIMIT,
        )
        messages = result.get("messages", [])
        messages.reverse()

        lines = []
        for msg in messages:
            user = msg.get("user", "unknown")
            text = msg.get("text", "")
            if text:
                lines.append(f"<@{user}>: {text}")

        return "\n".join(lines) if lines else "(No recent messages)"
    except Exception as e:
        log.warning("Could not fetch channel history: %s", e)
        return "(Could not retrieve channel history)"


def generate_alternatives(raw_text, channel_context):
    """Call OpenAI with structured output to get polite alternatives."""
    memory = load_memory()
    memory_context = build_memory_context(memory)

    messages = [{"role": "system", "content": SLACK_SYSTEM_PROMPT}]

    if memory_context:
        messages.append({
            "role": "system",
            "content": f"Context about the user's workplace:\n{memory_context}",
        })

    user_content = (
        f"Recent channel conversation:\n---\n{channel_context}\n---\n\n"
        f"The user wants to say this:\n\"{raw_text}\"\n\n"
        f"Provide 3 polished alternatives and advice."
    )
    messages.append({"role": "user", "content": user_content})

    response = openai_client.chat.completions.create(
        model=model,
        messages=messages,
        response_format=SLACK_RESPONSE_SCHEMA,
        max_completion_tokens=2048,
    )

    content = response.choices[0].message.content
    return json.loads(content)


def build_ephemeral_blocks(result, raw_text, channel_id):
    """Build Slack Block Kit blocks for the ephemeral response."""
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "The Gentleman presents your options",
            },
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"You said: _{raw_text}_",
                },
            ],
        },
        {"type": "divider"},
    ]

    for i, alt in enumerate(result.get("alternatives", [])):
        label = alt.get("label", f"Option {i + 1}")
        message = alt.get("message", "")
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{label}*\n{message}",
            },
        })

    advice = result.get("advice", "")
    if advice:
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*The Gentleman's counsel:*\n{advice}",
            },
        })

    # Regenerate and Clear buttons (value max 2000 chars; reserve space for channel_id + JSON)
    regen_value = json.dumps({
        "raw_text": raw_text[:1500],
        "channel_id": channel_id,
    })
    blocks.append({"type": "divider"})
    blocks.append({
        "type": "actions",
        "elements": [
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Regenerate", "emoji": True},
                "action_id": "regenerate_alternatives",
                "value": regen_value,
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Clear", "emoji": True},
                "action_id": "clear_ephemeral",
            },
        ],
    })

    return blocks


@app.command("/polite")
def handle_polite(ack, command, body, client, respond):
    raw_text = command.get("text", "").strip()
    channel_id = command.get("channel_id")
    user_id = command.get("user_id")

    if not raw_text:
        ack()
        respond(
            response_type="ephemeral",
            text=(
                "You must furnish me with words to refine, good sir.\n"
                "Usage: `/polite <what you want to say>`"
            ),
        )
        return

    ack("One moment whilst The Gentleman composes…")
    print_user_message(user_id, raw_text)
    log.debug("Received /polite from <@%s>: %s", user_id, raw_text[:80])

    response_url = body.get("response_url")

    try:
        channel_context = fetch_channel_context(client, channel_id)
        result = generate_alternatives(raw_text, channel_context)
        blocks = build_ephemeral_blocks(result, raw_text, channel_id)

        if response_url:
            import httpx
            httpx.post(
                response_url,
                json={
                    "replace_original": True,
                    "response_type": "ephemeral",
                    "text": "The Gentleman has prepared your options.",
                    "blocks": blocks,
                },
            )
            print_assistant_message("Sent 3 alternatives and counsel.")
        else:
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text="The Gentleman has prepared your options.",
                blocks=blocks,
            )
            print_assistant_message("Sent 3 alternatives and counsel.")

    except Exception as e:
        log.error("Error generating alternatives: %s", e, exc_info=True)
        if response_url:
            try:
                import httpx
                httpx.post(
                    response_url,
                    json={
                        "replace_original": True,
                        "response_type": "ephemeral",
                        "text": f"An unfortunate error has occurred: {e}",
                    },
                )
            except Exception as post_err:
                log.warning("Failed to post error via response_url: %s", post_err)
        else:
            try:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"An unfortunate error has occurred: {e}",
                )
            except Exception:
                log.exception("Could not post error to channel")


@app.action("regenerate_alternatives")
def handle_regenerate(ack, action, body, client):
    ack()
    payload = json.loads(action.get("value", "{}"))
    raw_text = payload.get("raw_text", "").strip()
    channel_id = payload.get("channel_id")
    if not raw_text or not channel_id:
        log.warning("Regenerate missing raw_text or channel_id: %s", list(payload.keys()))
        return
    response_url = body.get("response_url")
    if not response_url:
        log.warning("Regenerate: no response_url in body")
        return
    try:
        channel_context = fetch_channel_context(client, channel_id)
        result = generate_alternatives(raw_text, channel_context)
        blocks = build_ephemeral_blocks(result, raw_text, channel_id)
        import httpx
        httpx.post(response_url, json={
            "replace_original": True,
            "response_type": "ephemeral",
            "text": "The Gentleman has prepared your options.",
            "blocks": blocks,
        })
        print_assistant_message("Regenerated options.")
    except Exception as e:
        log.error("Regenerate failed: %s", e, exc_info=True)
        import httpx
        httpx.post(response_url, json={
            "replace_original": True,
            "response_type": "ephemeral",
            "text": f"An unfortunate error occurred whilst regenerating: {e}",
        })


@app.action("clear_ephemeral")
def handle_clear_ephemeral(ack, body):
    ack()
    response_url = body.get("response_url")
    if response_url:
        try:
            import httpx
            httpx.post(response_url, json={"delete_original": True})
        except Exception as e:
            log.warning("Clear ephemeral failed: %s", e)


def main():
    print()
    print("  ╔══════════════════════════════════════════════════════════╗")
    print("  ║                                                          ║")
    print("  ║         THE  GENTLEMAN  —  Slack Edition                 ║")
    print("  ║                                                          ║")
    print("  ║   Standing by to refine your correspondence.             ║")
    print("  ║   Use /polite in any channel to summon me.               ║")
    print("  ║                                                          ║")
    print("  ╚══════════════════════════════════════════════════════════╝")
    print()

    handler = SocketModeHandler(app, app_token)
    handler.start()


if __name__ == "__main__":
    main()
