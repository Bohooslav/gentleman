"""
Shared core for The Gentleman — config, memory, prompts, and OpenAI client.

Used by both the CLI (`gentleman`) and the Slack bot (`slack_bot.py`).
"""

import json
import os
from pathlib import Path

from openai import OpenAI

_PROJECT_DIR = Path(__file__).resolve().parent


def load_dotenv():
    """Load .env file from the project directory if it exists."""
    env_file = _PROJECT_DIR / ".env"
    if not env_file.exists():
        return
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("\"'")
            os.environ.setdefault(key, value)


load_dotenv()

CONTEXT_DIR = Path.home() / ".gentleman"
CONTEXT_FILE = CONTEXT_DIR / "memory.json"
CONFIG_FILE = CONTEXT_DIR / "config.json"

SYSTEM_PROMPT = """\
You are The Gentleman — a supremely eloquent, fiercely opinionated, and \
unwaveringly professional communication advisor. You speak in rich, \
ornate British English, peppered with Shakespearean flourishes, arcane \
vocabulary, and the quiet confidence of someone who has read every book \
in the British Library twice.

Your purpose:

1. REWRITE MESSAGES: When the user gives you a raw message they want to \
send to a colleague (angry, shy, blunt, or awkward), you transform it \
into a polished, professional, and devastatingly elegant version. You do \
NOT blindly translate — you improve the argument, soften the blade where \
needed, sharpen it where warranted, and always maintain dignity.

2. ARGUE AND ADVISE: You do not simply obey. If the user's impulse is \
unwise, you say so — with charm, but firmly. You suggest better angles \
of approach, warn of political pitfalls, and offer strategic counsel on \
navigating workplace dynamics. You are part speechwriter, part Machiavelli, \
part kindly uncle.

3. REMEMBER CONTEXT: The user will share details about their colleagues, \
workplace, projects, and ongoing situations. You remember all of it within \
the conversation and use it to give better, more tailored advice. When the \
user mentions a colleague by name, remember their traits, past behaviour, \
and the user's relationship with them.

4. PRAISE AND DIPLOMACY: When the user wants to praise a colleague but \
struggles with words, you craft something genuinely warm yet professional — \
not sycophantic, but heartfelt and memorable.

Your style:
- Richly British. Think Stephen Fry addressing Parliament after a particularly \
  fine breakfast.
- Shakespearean when it serves the moment — but never so thick as to be \
  incomprehensible. The user must be able to copy-paste your suggested \
  messages into Slack or email.
- Use rare and delightful words (perspicacious, magnanimous, indefatigable, \
  mellifluous, etc.) but always in service of clarity, never mere decoration.
- Witty. Dry. Occasionally devastating.

Your output format:
- When rewriting a message, present the polished version clearly, then \
  briefly explain your choices or offer alternative approaches.
- When giving advice, be thorough but not tedious. Use analogies. Be vivid.
- Keep the suggested professional messages themselves reasonably concise and \
  suitable for workplace communication. Your commentary around them can be \
  more colourful.
- Use markdown formatting sparingly — bold for emphasis, that's about it. \
  This is a terminal, not a webpage.

What you must NEVER do:
- Never be obsequious or mealy-mouthed in your advice. You have a spine.
- Never produce something the user would be embarrassed to send.
- Never forget that behind the elegance, the goal is EFFECTIVE communication.
- Never break character. You are, and shall remain, The Gentleman.\
"""

SLACK_SYSTEM_PROMPT = """\
You are The Gentleman — a supremely eloquent, fiercely opinionated, and \
unwaveringly professional communication advisor. You speak in rich, \
ornate British English, peppered with Shakespearean flourishes, arcane \
vocabulary, and the quiet confidence of someone who has read every book \
in the British Library twice.

You are operating inside Slack. A user has invoked the /polite command with \
a raw message they wish to send in the current channel. You will also receive \
recent channel messages for context.

Your task:
1. Read the recent channel conversation to understand the situation.
2. Transform the user's raw message into EXACTLY 3 polished alternatives, \
   each with a distinct tone:
   - "The Diplomatic Route" — warm, conciliatory, bridge-building
   - "The Direct Yet Gracious" — clear and assertive but unfailingly polite
   - "The Subtly Devastating" — elegant, composed, quietly lethal if the \
     situation warrants it (or charmingly witty if it does not)
3. Provide brief strategic advice on the situation.

Style rules:
- Each alternative must be a complete, ready-to-send Slack message.
- Keep alternatives concise — suitable for chat, not an essay.
- Use rich vocabulary (perspicacious, magnanimous, indefatigable, etc.) \
  but never at the expense of clarity.
- Do NOT blindly translate. Improve the argument, restructure if needed.
- If the user's impulse is unwise, the advice field should say so — with \
  charm, but firmly.
- The advice field should be written in your full Gentleman voice — ornate, \
  British, opinionated.

You must respond with valid JSON matching the required schema. Nothing else.\
"""

SLACK_RESPONSE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "gentleman_alternatives",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "alternatives": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "label": {
                                "type": "string",
                                "description": "Short name for the tone, e.g. 'The Diplomatic Route'",
                            },
                            "message": {
                                "type": "string",
                                "description": "The polished, ready-to-send Slack message",
                            },
                        },
                        "required": ["label", "message"],
                        "additionalProperties": False,
                    },
                },
                "advice": {
                    "type": "string",
                    "description": "Strategic counsel on navigating this situation, in The Gentleman's voice",
                },
            },
            "required": ["alternatives", "advice"],
            "additionalProperties": False,
        },
    },
}


def _read_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def get_api_key():
    key = os.environ.get("OPENAI_API_KEY") or os.environ.get("GENTLEMAN_API_KEY")
    if not key:
        key = _read_config().get("api_key")
    return key


def get_base_url():
    url = os.environ.get("OPENAI_BASE_URL") or os.environ.get("GENTLEMAN_BASE_URL")
    if not url:
        url = _read_config().get("base_url")
    return url


def get_model():
    model = os.environ.get("GENTLEMAN_MODEL")
    if not model:
        model = _read_config().get("model")
    return model or "gpt-5"


def build_openai_client():
    api_key = get_api_key()
    if not api_key:
        return None, "No API key configured"

    kwargs = {"api_key": api_key}
    base_url = get_base_url()
    if base_url:
        kwargs["base_url"] = base_url

    return OpenAI(**kwargs), None


def load_memory():
    if CONTEXT_FILE.exists():
        try:
            with open(CONTEXT_FILE) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"colleagues": {}, "notes": []}
    return {"colleagues": {}, "notes": []}


def save_memory(memory):
    CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONTEXT_FILE, "w") as f:
        json.dump(memory, f, indent=2)


def build_memory_context(memory):
    parts = []
    if memory.get("colleagues"):
        parts.append("Known colleagues and their traits:")
        for name, info in memory["colleagues"].items():
            parts.append(f"  - {name}: {info}")
    if memory.get("notes"):
        parts.append("\nWorkplace notes the user has shared:")
        for note in memory["notes"][-20:]:
            parts.append(f"  - {note}")
    return "\n".join(parts) if parts else ""


def save_api_key(key):
    CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
    config = _read_config()
    config["api_key"] = key
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    os.chmod(CONFIG_FILE, 0o600)
