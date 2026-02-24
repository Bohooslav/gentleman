# Slack App Setup Guide

Step-by-step instructions for creating and configuring the Slack app for The Gentleman bot.

## 1. Create the App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click **"Create New App"**
3. Choose **"From scratch"**
4. Name it **"The Gentleman"** and pick your workspace
5. Click **"Create App"**

## 2. Enable Socket Mode

The bot connects to Slack via WebSocket (no public URL needed).

1. In the left sidebar: **Settings > Socket Mode**
2. Toggle **"Enable Socket Mode"** to ON
3. You'll be prompted to create an **App-Level Token**:
   - Name it something like `gentleman-socket`
   - Add the scope: **`connections:write`**
   - Click **"Generate"**
4. **Copy the `xapp-...` token** — this is your `SLACK_APP_TOKEN`

## 3. Add Bot Token Scopes

Go to **Features > OAuth & Permissions**, scroll to **"Scopes" > "Bot Token Scopes"**, and add:

| Scope | Why the bot needs it |
|---|---|
| `chat:write` | Post (and update) ephemeral messages with options and buttons |
| `commands` | Registers the `/polite` slash command |
| `channels:history` | Reads recent messages in **public** channels for context |
| `groups:history` | Reads recent messages in **private** channels for context |
| `im:history` | Reads recent messages in **direct messages** for context |
| `mpim:history` | Reads recent messages in **group DMs** for context |
| `channels:read` | Access public channel metadata |
| `groups:read` | Access private channel metadata |

Deleting or replacing those ephemeral messages (e.g. when the user clicks **Clear** or **Regenerate**) uses the `response_url` Slack sends in the interaction payload. No extra scope is required for that.

## 4. Enable Interactivity

The bot uses interactive buttons (Regenerate, Clear), so interactivity must be enabled.

1. Go to **Features > Interactivity & Shortcuts**
2. Toggle **"Interactivity"** to ON
3. Since Socket Mode is on, you **don't need to fill in the Request URL** — Slack routes events through the socket connection

## 5. Create the Slash Command

1. Go to **Features > Slash Commands**
2. Click **"Create New Command"**
3. Fill in:

| Field | Value |
|---|---|
| Command | `/polite` |
| Short Description | `Refine your message with The Gentleman` |
| Usage Hint | `[what you want to say]` |

If asked for a Request URL, enter anything (e.g. `https://localhost`) — it won't be used with Socket Mode.

## 6. Install to Workspace

1. Go to **Settings > Install App**
2. Click **"Install to Workspace"**
3. Review the permissions and click **"Allow"**
4. **Copy the "Bot User OAuth Token"** (`xoxb-...`) — this is your `SLACK_BOT_TOKEN`

## 7. Configure the Bot

Put both tokens in your `.env` file:

```
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
```

| Variable | Token prefix | Where to find it |
|---|---|---|
| `SLACK_BOT_TOKEN` | `xoxb-` | Settings > Install App > Bot User OAuth Token |
| `SLACK_APP_TOKEN` | `xapp-` | Settings > Basic Information > App-Level Tokens |

## 8. Invite the Bot to Channels

In any Slack channel where you want `/polite` to work, type:

```
/invite @The Gentleman
```

The bot must be a channel member to read conversation history.

## Token Reference

| Token | Prefix | Purpose |
|---|---|---|
| Bot User OAuth Token | `xoxb-` | Authenticates API calls (read history, post messages) |
| App-Level Token | `xapp-` | Establishes the Socket Mode WebSocket connection |

Both tokens are required. The `xoxb-` token is scoped to the bot permissions configured above. The `xapp-` token only needs `connections:write` and is used solely for the socket connection.
