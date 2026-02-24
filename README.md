# The Gentleman

A CLI agent and Slack bot that transforms your raw, unfiltered workplace thoughts into eloquent, dignified, and devastatingly polite professional responses — with Shakespearean flair and British gravitas.

## What it does

- **Rewrites your messages** — Type what you *want* to say. Get back what you *should* say.
- **Argues with you** — If your approach is unwise, The Gentleman will tell you so (politely, of course).
- **Remembers context** — Share details about colleagues, projects, and situations. It remembers and tailors advice accordingly.
- **Gives strategic advice** — Navigate workplace politics, difficult conversations, and delicate situations.
- **Crafts praise** — When you want to commend a colleague but can't find the words.
- **Slack integration** — `/polite` slash command with interactive buttons in every channel.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configuration

The Gentleman needs an API key for an OpenAI-compatible LLM service. Provide it any of these ways:

| Method | Details |
|--------|---------|
| Environment variable | `export OPENAI_API_KEY=sk-...` |
| Environment variable | `export GENTLEMAN_API_KEY=sk-...` |
| Interactive | Run `./gentleman` and enter the key when prompted (stored in `~/.gentleman/config.json`) |

### Optional settings

| Variable | Purpose | Default |
|----------|---------|---------|
| `GENTLEMAN_MODEL` | LLM model to use | `gpt-4o` |
| `GENTLEMAN_BASE_URL` or `OPENAI_BASE_URL` | Custom API endpoint (for local LLMs, Azure, etc.) | OpenAI default |

These can also be set in `~/.gentleman/config.json`:

```json
{
  "api_key": "sk-...",
  "model": "gpt-4o",
  "base_url": "https://api.openai.com/v1"
}
```

---

## CLI Usage

```bash
./gentleman
```

Then just type. Examples:

```
You: tell mike his code review is garbage and he clearly didn't even read my PR

You: I want to praise Sarah for her great architecture proposal but I don't know how to say it without sounding weird

You: my manager keeps taking credit for my work, what do I do

You: /save Mike is the senior dev, very territorial about the backend codebase

You: /memory
```

### CLI Commands

| Command | Description |
|---------|-------------|
| `/help` | Show available commands |
| `/memory` | See what The Gentleman remembers |
| `/save <note>` | Store a workplace note for future reference |
| `/forget` | Wipe all memory |
| `/quit` | Exit (also `/exit`, `Ctrl+D`, `Ctrl+C`) |

---

## Slack Bot

The Gentleman also runs as a Slack bot with the `/polite` slash command. It reads recent channel conversation for context, generates 3 polished alternatives with distinct tones, and lets you send your favourite with a single click.

### 1. Create a Slack App

Go to [api.slack.com/apps](https://api.slack.com/apps) and create a new app **From scratch**.

### 2. Enable Socket Mode

- Go to **Settings > Socket Mode** and enable it.
- Generate an **App-Level Token** with the `connections:write` scope. This gives you an `xapp-...` token.

### 3. Add Bot Token Scopes

Go to **Features > OAuth & Permissions > Scopes > Bot Token Scopes** and add:

| Scope | Purpose |
|-------|---------|
| `commands` | Register slash commands |
| `channels:history` | Read public channel messages for context |
| `groups:history` | Read private channel messages for context |
| `im:history` | Read DM messages for context |
| `mpim:history` | Read group DM messages for context |
| `channels:read` | Access channel info |
| `groups:read` | Access private channel info |
| `chat:write` | Post the chosen polished message |

### 4. Create the Slash Command

Go to **Features > Slash Commands** and create:

| Field | Value |
|-------|-------|
| Command | `/polite` |
| Short Description | Refine your message with The Gentleman |
| Usage Hint | `[what you want to say]` |

### 5. Install to Workspace

Go to **Settings > Install App** and install it to your workspace. Copy the **Bot User OAuth Token** (`xoxb-...`).

### 6. Invite the Bot

In each Slack channel where you want to use `/polite`, invite the bot:

```
/invite @YourBotName
```

### 7. Run the Bot

Set environment variables and start:

```bash
export SLACK_BOT_TOKEN="xoxb-your-bot-token"
export SLACK_APP_TOKEN="xapp-your-app-token"
export OPENAI_API_KEY="sk-your-openai-key"

source venv/bin/activate
python slack_bot.py
```

### How it works

1. Type `/polite this code review is garbage` in any channel
2. The Gentleman reads the last 15 messages for context
3. You receive an **ephemeral message** (only you can see it) with 3 alternatives:
   - **The Diplomatic Route** — warm, conciliatory, bridge-building
   - **The Direct Yet Gracious** — clear and assertive but polite
   - **The Subtly Devastating** — elegant, composed, quietly lethal
4. Each alternative has a **"Send this"** button
5. Click one — it gets posted to the channel as a regular message
6. The Gentleman also provides strategic advice below the alternatives

---

## Project structure

| File | Purpose |
|------|---------|
| `core.py` | Shared logic: prompts, config, memory, OpenAI client |
| `gentleman` | CLI interface (executable) |
| `slack_bot.py` | Slack bot (Socket Mode) |
| `requirements.txt` | Python dependencies |

## Data storage

All persistent data lives in `~/.gentleman/`:

- `config.json` — API key and settings (file permissions: 600)
- `memory.json` — Workplace notes and colleague information
- `readline_history` — Input history for arrow-key recall (CLI only)
