# NOVA 2.0 — rebuild branch

NOVA 2.0 is a modular replacement backend being developed alongside the existing app.
The original `main.py` remains untouched. This keeps the current deployment recoverable
while the new backend is tested.

## What is included

- Configurable OpenAI-compatible model provider (Groq by default).
- Model and endpoint controlled through environment variables.
- SQLite-backed conversation history and explicit long-term memories.
- Memory is only saved from a clear "remember ..." request or the authenticated memory API.
- Image analysis endpoint with image type and size validation.
- Session-bound authentication and constant-time secret comparisons.
- Clear health/status endpoints and safe client-facing provider errors.
- Existing `index.html` and `login.html` can be reused.

## Run locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Set environment variables (never commit real keys):

```bash
export NOVA_ACCESS_KEY="choose-a-long-random-secret"
export NOVA_AI_API_KEY="your-provider-api-key"
export NOVA_AI_BASE_URL="https://api.groq.com/openai/v1"
export NOVA_AI_MODEL="openai/gpt-oss-20b"
export NOVA_VISION_MODEL="Qwen/Qwen3-VL-30B-A3B-Instruct"
export NOVA_COOKIE_SECURE="false"
export NOVA_DATABASE_PATH="data/nova.sqlite3"
uvicorn main_v2:app --reload
```

For production, set `NOVA_COOKIE_SECURE=true` and use HTTPS. Use a persistent disk
for `NOVA_DATABASE_PATH` on hosts with ephemeral filesystems. A SQLite database on
an ephemeral deployment filesystem will not survive redeploys.

## Provider configuration

- `NOVA_AI_API_KEY`: preferred key; falls back to `GROQ_API_KEY`.
- `NOVA_AI_BASE_URL`: OpenAI-compatible API endpoint.
- `NOVA_AI_MODEL`: chat model identifier.
- `NOVA_VISION_MODEL`: vision-capable model identifier supported by the same provider.

Changing providers does not require code changes, but the selected provider must support
the requested model and, for image analysis, image input.

## Deployment migration

Do not switch the production start command until this branch passes local and hosted tests.
When ready, change the start command to:

```bash
uvicorn main_v2:app --host 0.0.0.0 --port $PORT
```

The current legacy backend and programming agent are deliberately preserved during this
migration. Features such as web search, external app actions, and autonomous code execution
are not claimed to exist in this first rebuild. Add them as separately permissioned tools
after the new core is stable.
