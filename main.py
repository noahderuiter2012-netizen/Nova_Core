import os
import re
import time
import secrets
import uuid
import json

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from openai import OpenAI
from supabase import create_client, Client


# ============================================================
# NOVA CORE
# ============================================================

app = FastAPI(title="Nova Core")


# ============================================================
# ENVIRONMENT
# ============================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
HF_TOKEN = os.getenv("HF_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

NOVA_ACCESS_KEY = os.getenv("NOVA_ACCESS_KEY")
NOVA_DEVELOPER_KEY = os.getenv("NOVA_DEVELOPER_KEY")


# ============================================================
# AI CLIENT
# ============================================================

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing. Add it in Render Environment.")

# Main chat uses Groq.
client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY
)

# Vision remains on Hugging Face. Chat can start even if vision is not configured.
vision_client = None
if HF_TOKEN:
    vision_client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=HF_TOKEN
    )


# ============================================================
# SUPABASE
# ============================================================

supabase: Client | None = None

if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_SERVICE_ROLE_KEY
    )


# ============================================================
# MODELS
# ============================================================

class ChatMessage(BaseModel):
    message: str


class VisionMessage(BaseModel):
    message: str
    image: str


class AuthRequest(BaseModel):
    key: str


class ConfirmationRequest(BaseModel):
    confirmation_id: str



class MemoryWriteRequest(BaseModel):
    memory_key: str
    memory_value: str



class MemoryValueRequest(BaseModel):
    memory_value: str


# ============================================================
# SHORT-TERM CONVERSATION MEMORY
# ============================================================

conversation_memory = {}

MAX_CONVERSATION_MESSAGES = 12


def get_session_id(request: Request):
    session_id = request.cookies.get("nova_session")

    if not session_id:
        session_id = str(uuid.uuid4())

    return session_id


def get_conversation(session_id: str):
    return conversation_memory.get(
        session_id,
        []
    )


def add_conversation_message(
    session_id: str,
    role: str,
    content: str
):
    if session_id not in conversation_memory:
        conversation_memory[session_id] = []

    conversation_memory[session_id].append(
        {
            "role": role,
            "content": content
        }
    )

    conversation_memory[session_id] = (
        conversation_memory[session_id]
        [-MAX_CONVERSATION_MESSAGES:]
    )


def clear_conversation(session_id: str):
    conversation_memory.pop(
        session_id,
        None
    )


# ============================================================
# CONFIRMATIONS
# ============================================================

pending_confirmations = {}

CONFIRMATION_EXPIRY_SECONDS = 120


def create_confirmation(
    session_id: str,
    action: str,
    target: str
):
    confirmation_id = secrets.token_urlsafe(24)

    pending_confirmations[
        confirmation_id
    ] = {
        "session_id": session_id,
        "action": action,
        "target": target,
        "created_at": time.time()
    }

    return confirmation_id


def get_confirmation(
    confirmation_id: str,
    session_id: str
):
    confirmation = pending_confirmations.get(
        confirmation_id
    )

    if not confirmation:
        return None

    if confirmation["session_id"] != session_id:
        return None

    if (
        time.time()
        - confirmation["created_at"]
        > CONFIRMATION_EXPIRY_SECONDS
    ):
        pending_confirmations.pop(
            confirmation_id,
            None
        )
        return None

    return confirmation


def remove_confirmation(
    confirmation_id: str
):
    pending_confirmations.pop(
        confirmation_id,
        None
    )


# ============================================================
# AUTHENTICATION
# ============================================================

def require_access(request: Request):
    access_cookie = request.cookies.get(
        "nova_access"
    )

    if not NOVA_ACCESS_KEY:
        raise HTTPException(
            status_code=500,
            detail="NOVA_ACCESS_KEY is not configured."
        )

    if access_cookie != NOVA_ACCESS_KEY:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized."
        )


def require_developer(request: Request):
    developer_key = request.headers.get(
        "X-Developer-Key"
    )

    if not NOVA_DEVELOPER_KEY:
        raise HTTPException(
            status_code=500,
            detail="NOVA_DEVELOPER_KEY is not configured."
        )

    if developer_key != NOVA_DEVELOPER_KEY:
        raise HTTPException(
            status_code=403,
            detail="Developer access denied."
        )


# ============================================================
# MEMORY
# ============================================================

def get_noah_memory(include_sensitive: bool = False):
    if not supabase:
        return []

    try:
        result = (
            supabase
            .table("nova_memory")
            .select("*")
            .eq("user_id", "noah")
            .execute()
        )

        memories = result.data or []

        # Chat and vision receive only non-sensitive memories. The
        # authenticated management screen may inspect flagged legacy
        # entries so the owner can remove them.
        if include_sensitive:
            return memories

        return [
            memory for memory in memories
            if not is_sensitive_memory_candidate(
                str(memory.get("memory_key", "")),
                str(memory.get("memory_value", ""))
            )
        ]

    except Exception as error:
        print("Memory read error:", type(error).__name__)
        return []


def save_memory(
    memory_key: str,
    memory_value: str
):
    if not supabase:
        return False

    try:
        existing = (
            supabase
            .table("nova_memory")
            .select("*")
            .eq("user_id", "noah")
            .eq("memory_key", memory_key)
            .execute()
        )

        if existing.data:
            memory_id = existing.data[0]["id"]

            (
                supabase
                .table("nova_memory")
                .update(
                    {
                        "memory_value": memory_value
                    }
                )
                .eq("id", memory_id)
                .execute()
            )

        else:
            (
                supabase
                .table("nova_memory")
                .insert(
                    {
                        "user_id": "noah",
                        "memory_key": memory_key,
                        "memory_value": memory_value
                    }
                )
                .execute()
            )

        return True

    except Exception as error:
        print("Memory save error:", error)
        return False


def validate_memory_input(memory_key: str, memory_value: str):
    """Validate a memory before it is stored or changed."""
    key = re.sub(r"[^a-zA-Z0-9_]+", "_", memory_key.strip()).strip("_").lower()
    value = memory_value.strip()

    if not key or len(key) > 80:
        raise HTTPException(status_code=400, detail="Memory key must be 1–80 letters, numbers, or underscores.")

    if not value or len(value) > 500:
        raise HTTPException(status_code=400, detail="Memory value must be 1–500 characters.")

    if is_sensitive_memory_candidate(key, value):
        raise HTTPException(
            status_code=400,
            detail="Nova does not store passwords, contact details, precise location, health information, or other sensitive personal data."
        )

    return key, value


def update_saved_memory(memory_key: str, memory_value: str):
    if not supabase:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured.")

    try:
        result = (
            supabase.table("nova_memory")
            .select("id")
            .eq("user_id", "noah")
            .eq("memory_key", memory_key)
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="That memory was not found.")

        (
            supabase.table("nova_memory")
            .update({"memory_value": memory_value})
            .eq("user_id", "noah")
            .eq("memory_key", memory_key)
            .execute()
        )
        return True
    except HTTPException:
        raise
    except Exception as error:
        print("Memory update error:", type(error).__name__)
        raise HTTPException(status_code=503, detail="Nova could not update persistent memory right now.")


def delete_saved_memory(memory_key: str):
    if not supabase:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured.")

    try:
        result = (
            supabase.table("nova_memory")
            .select("id")
            .eq("user_id", "noah")
            .eq("memory_key", memory_key)
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="That memory was not found.")

        (
            supabase.table("nova_memory")
            .delete()
            .eq("user_id", "noah")
            .eq("memory_key", memory_key)
            .execute()
        )
        return True
    except HTTPException:
        raise
    except Exception as error:
        print("Memory delete error:", type(error).__name__)
        raise HTTPException(status_code=503, detail="Nova could not delete that memory right now.")


def extract_memory(message: str):
    text = message.strip()

    patterns = [
        (
            r"my favorite color is (.+)",
            "favorite_color"
        ),
        (
            r"my favorite game is (.+)",
            "favorite_game"
        ),
        (
            r"my name is (.+)",
            "name"
        ),
        (
            r"i like (.+)",
            "likes"
        ),
        (
            r"i dislike (.+)",
            "dislikes"
        ),
        (
            r"i hate (.+)",
            "dislikes"
        )
    ]

    for pattern, key in patterns:
        match = re.fullmatch(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            value = match.group(1).strip()

            if value:
                return {
                    "memory_key": key,
                    "memory_value": value
                }

    return None


def is_sensitive_memory_candidate(key: str, value: str):
    combined = f"{key} {value}".lower()

    blocked_terms = (
        "password", "passcode", "api key", "token", "secret",
        "health", "medical", "diagnosis", "medication", "symptom",
        "address", "phone", "email", "school", "date of birth",
        "birthday", "age", "born", "name", "religion", "political", "sexual", "bank",
        "credit card", "financial account", "precise location",
        "weight", "height", "blood", "anxiety", "depression",
        "mental health", "disability", "allergy", "doctor",
        "hospital", "therapy", "diagnosis", "gender identity"
    )

    if any(term in combined for term in blocked_terms):
        return True

    if re.search(r"\b(?:i am|i'm)\s+\d{1,2}\b", value.lower()):
        return True

    if re.search(r"\bmy name is\b|\b\d{1,2}\s+years? old\b", value.lower()):
        return True

    if re.search(r"\b\S+@\S+\.\S+\b", value):
        return True

    if re.search(r"\b\d{7,}\b", value):
        return True

    return False


def automatically_extract_memories(user_message: str):
    """Store a few durable, explicitly stated, non-sensitive user facts."""
    if not supabase or not user_message.strip():
        return 0

    try:
        extraction = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract durable facts explicitly stated by the user. "
                        "Return JSON only in this shape: "
                        '{"memories":[{"key":"short_snake_case_label",'
                        '"category":"preference|interest|project|goal|communication",'
                        '"value":"concise fact"}]}. '
                        "Return at most 3 facts. Do not infer facts from the "
                        "assistant. Do not save temporary requests, one-off "
                        "questions, guesses, secrets, credentials, contact "
                        "details, exact locations, health information, or other "
                        "sensitive personal information. Prefer stable project "
                        "decisions and general preferences. If there is nothing "
                        "worth remembering, return an empty memories array."
                    )
                },
                {
                    "role": "user",
                    "content": user_message[:5000]
                }
            ],
            max_tokens=300
        )

        raw = extraction.choices[0].message.content or ""
        parsed = json.loads(raw)
        candidates = parsed.get("memories", [])
        saved_count = 0

        allowed_categories = {
            "preference", "interest", "project", "goal", "communication"
        }

        for item in candidates[:3]:
            if not isinstance(item, dict):
                continue

            key = re.sub(
                r"[^a-z0-9_]+",
                "_",
                str(item.get("key", "")).lower()
            ).strip("_")[:48]

            category = str(item.get("category", "")).lower().strip()
            value = str(item.get("value", "")).strip()[:240]

            if (
                not key
                or category not in allowed_categories
                or not value
                or is_sensitive_memory_candidate(key, value)
            ):
                continue

            if save_memory(f"auto_{category}_{key}", value):
                saved_count += 1

        return saved_count

    except Exception as error:
        print("Automatic memory extraction error:", type(error).__name__)
        return 0


def call_ai_with_retry(ai_client, **kwargs):
    """Retry one time only for errors that are plausibly temporary."""
    for attempt in range(2):
        try:
            return ai_client.chat.completions.create(**kwargs)
        except Exception as error:
            status_code = getattr(error, "status_code", None)
            error_type = type(error).__name__
            transient = (
                status_code in {408, 409, 425, 429, 500, 502, 503, 504}
                or error_type in {
                    "APIConnectionError", "APITimeoutError",
                    "RateLimitError", "InternalServerError"
                }
            )

            if attempt == 0 and transient:
                time.sleep(1)
                continue

            raise


def explain_ai_failure(error):
    """Ask Nova to explain the failure; use a truthful fallback if unavailable."""
    error_type = type(error).__name__
    status_code = getattr(error, "status_code", None)

    # Give Nova one chance to explain the failure conversationally.
    # Only send safe diagnostic labels, never raw provider messages or secrets.
    try:
        explanation_response = call_ai_with_retry(
            client,
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Nova. Explain a failed request in your own "
                        "clear, natural words. Use only the diagnostic facts "
                        "provided. Do not guess, claim the issue is fixed, "
                        "or reveal credentials. Briefly explain what happened "
                        "and the next useful step. No headings or bullet points."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"The request failed after one retry. "
                        f"Error type: {error_type}. "
                        f"HTTP status: {status_code if status_code is not None else 'unavailable'}."
                    )
                }
            ],
            max_tokens=180
        )
        explanation = (
            explanation_response.choices[0].message.content or ""
        ).strip()

        if explanation:
            return explanation

    except Exception as explanation_error:
        print(
            "Nova failure explanation unavailable:",
            type(explanation_error).__name__
        )

    if error_type == "RateLimitError" or status_code == 429:
        return (
            "I tried your request again, but the AI provider is still "
            "temporarily limiting requests. I couldn't finish this one. "
            "Please wait a little and try again."
        )

    if error_type in {"APIConnectionError", "APITimeoutError"}:
        return (
            "I retried, but I still couldn't get a reliable connection to "
            "the AI service. Your request did not complete. Please try again "
            "shortly; if this keeps happening, my hosting or provider "
            "connection needs checking."
        )

    if error_type == "AuthenticationError" or status_code in {401, 403}:
        return (
            "I tried again, but the AI service rejected my authentication. "
            "This usually means the server's API credential or provider "
            "permissions need attention. I can't fix that from this chat."
        )

    if status_code in {400, 404, 422}:
        return (
            "I retried the request, but the AI service rejected its format "
            "or configuration again. This looks like a request or model "
            "configuration issue, so the server setup needs checking."
        )

    if status_code and status_code >= 500:
        return (
            "I tried the request again, but the AI provider continued "
            "returning a server error. The problem appears to be on the "
            "provider side or in the connection to it."
        )

    return (
        "I tried your request again, but it still failed. I couldn't "
        "confirm the exact cause from the error information available, "
        "so I don't want to guess. The server log will contain the "
        "technical details needed to diagnose it."
    )


def is_memory_request(message: str):
    lower = message.lower()

    keywords = [
        "remember that",
        "remember this",
        "remember i",
        "remember my",
        "don't forget",
        "do not forget",
        "my favorite",
        "my name is",
        "i like",
        "i dislike",
        "i hate"
    ]

    return any(
        keyword in lower
        for keyword in keywords
    )


# ============================================================
# PERMISSION ENGINE
# ============================================================

ACTION_PERMISSIONS = {
    "open_app": "low",
    "open_website": "low",
    "set_timer": "low",
    "read_screen": "low",
    "search_web": "low",

    "send_message": "high",
    "send_email": "high",
    "delete_file": "high",
    "change_setting": "high",

    "change_security": "blocked",
    "share_credentials": "blocked",
    "disable_security": "blocked"
}


def get_action_permission(action: str):
    return ACTION_PERMISSIONS.get(
        action,
        "blocked"
    )


def permission_allows_automatic(action: str):
    return (
        get_action_permission(action)
        == "low"
    )


def permission_requires_confirmation(
    action: str
):
    return (
        get_action_permission(action)
        == "high"
    )


def permission_blocks(action: str):
    return (
        get_action_permission(action)
        == "blocked"
    )

# ============================================================
# TIMER ENGINE
# ============================================================

active_timers = {}


def parse_timer_seconds(text: str):
    lower = text.lower()

    minute_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:minutes?|mins?|m)\b",
        lower
    )

    second_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:seconds?|secs?|s)\b",
        lower
    )

    hour_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b",
        lower
    )

    total_seconds = 0

    if hour_match:
        total_seconds += int(
            float(hour_match.group(1)) * 3600
        )

    if minute_match:
        total_seconds += int(
            float(minute_match.group(1)) * 60
        )

    if second_match:
        total_seconds += int(
            float(second_match.group(1))
        )

    if total_seconds <= 0:
        return None

    return total_seconds


def create_timer(
    session_id: str,
    seconds: int
):
    timer_id = secrets.token_urlsafe(16)


    end_time = time.time() + seconds

    active_timers[timer_id] = {
        "timer_id": timer_id,
        "session_id": session_id,
        "duration_seconds": seconds,
        "created_at": time.time(),
        "end_time": end_time,
        "finished": False
    }

    return timer_id


def get_timer(timer_id: str):
    return active_timers.get(
        timer_id
    )


def update_finished_timers():
    now = time.time()

    for timer in active_timers.values():

        if (
            not timer["finished"]
            and now >= timer["end_time"]
        ):
            timer["finished"] = True


def format_duration(seconds: int):
    if seconds < 60:
        return f"{seconds} second(s)"

    minutes = seconds // 60
    remaining_seconds = seconds % 60

    if remaining_seconds == 0:
        return f"{minutes} minute(s)"

    return (
        f"{minutes} minute(s) "
        f"and {remaining_seconds} second(s)"
    )
# ============================================================
# STRUCTURED PLANNER
# ============================================================

def nova_plan(message: str):
    text = message.strip()
    lower = text.lower()

    if is_memory_request(message):
        return {
            "type": "memory",
            "action": None,
            "target": None,
            "permission": None
        }

    website_match = re.search(
        r"(?:open|go to|visit)\s+"
        r"(https?://\S+|www\.\S+|\S+\.(?:com|net|org|nl|io))",
        text,
        re.IGNORECASE
    )

    if website_match:
        target = website_match.group(1).strip()

        return {
            "type": "action",
            "action": "open_website",
            "target": target,
            "permission": get_action_permission(
                "open_website"
            )
        }

    app_match = re.search(
        r"(?:open|launch|start)\s+(.+)",
        text,
        re.IGNORECASE
    )

    if app_match:
        target = app_match.group(1).strip()

        return {
            "type": "action",
            "action": "open_app",
            "target": target,
            "permission": get_action_permission(
                "open_app"
            )
        }

    if (
        "timer" in lower
        or "countdown" in lower
    ):
        return {
            "type": "action",
            "action": "set_timer",
            "target": text,
            "permission": get_action_permission(
                "set_timer"
            )
        }

    if (
        "send a message" in lower
        or "send message" in lower
        or lower.startswith("text ")
    ):
        return {
            "type": "action",
            "action": "send_message",
            "target": text,
            "permission": get_action_permission(
                "send_message"
            )
        }

    if (
        "send an email" in lower
        or "send email" in lower
        or lower.startswith("email ")
    ):
        return {
            "type": "action",
            "action": "send_email",
            "target": text,
            "permission": get_action_permission(
                "send_email"
            )
        }

    if (
        "delete file" in lower
        or "delete the file" in lower
        or "remove file" in lower
    ):
        return {
            "type": "action",
            "action": "delete_file",
            "target": text,
            "permission": get_action_permission(
                "delete_file"
            )
        }

    if (
        "change setting" in lower
        or "change the setting" in lower
        or "change settings" in lower
    ):
        return {
            "type": "action",
            "action": "change_setting",
            "target": text,
            "permission": get_action_permission(
                "change_setting"
            )
        }

    if (
        "change security" in lower
        or "disable security" in lower
        or "turn off security" in lower
    ):
        action = (
            "disable_security"
            if (
                "disable" in lower
                or "turn off" in lower
            )
            else "change_security"
        )

        return {
            "type": "action",
            "action": action,
            "target": text,
            "permission": get_action_permission(
                action
            )
        }

    if any(
        phrase in lower
        for phrase in [
            "search for",
            "search the web",
            "look up",
            "latest news",
            "what happened today"
        ]
    ):
        return {
            "type": "action",
            "action": "search_web",
            "target": text,
            "permission": get_action_permission(
                "search_web"
            )
        }

    return {
        "type": "chat",
        "action": None,
        "target": None,
        "permission": None
    }


def nova_execute(plan, message: str):
    if not plan:
        return None

    if plan["type"] == "memory":
        return "memory"

    if plan["type"] == "chat":
        return None

    if plan["type"] == "action":
        action = plan["action"]
        permission = get_action_permission(action)

        if permission == "blocked":
            return {
                "status": "blocked",
                "action": action,
                "target": plan["target"],
                "permission": "blocked"
            }

        if permission == "high":
            return {
                "status": "confirmation_required",
                "action": action,
                "target": plan["target"],
                "permission": "high"
            }

        if permission == "low":
            return {
                "status": "allowed",
                "action": action,
                "target": plan["target"],
                "permission": "low"
            }

    return None


# ============================================================
# BASIC ROUTES
# ============================================================

@app.get("/")
def home(request: Request):
    access_cookie = request.cookies.get(
        "nova_access"
    )

    if access_cookie != NOVA_ACCESS_KEY:
        return RedirectResponse(
            url="/login",
            status_code=302
        )

    try:
        with open(
            "index.html",
            "r",
            encoding="utf-8"
        ) as file:
            html = file.read()

        return HTMLResponse(html)

    except FileNotFoundError:
        return HTMLResponse(
            "<h1>Nova is online.</h1>"
        )


@app.get("/login")
def login():
    try:
        with open(
            "login.html",
            "r",
            encoding="utf-8"
        ) as file:
            return HTMLResponse(
                file.read()
            )

    except FileNotFoundError:
        return HTMLResponse(
            "<h1>Nova Login</h1>"
        )


@app.post("/auth")
def authenticate(data: AuthRequest):
    if not NOVA_ACCESS_KEY:
        raise HTTPException(
            status_code=500,
            detail="NOVA_ACCESS_KEY is not configured."
        )

    if data.key != NOVA_ACCESS_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid access key."
        )

    response = RedirectResponse(
        url="/",
        status_code=303
    )

    response.set_cookie(
        key="nova_access",
        value=NOVA_ACCESS_KEY,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=604800
    )

    response.set_cookie(
        key="nova_session",
        value=str(uuid.uuid4()),
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=604800
    )

    return response


@app.get("/developer/status")
def developer_status(request: Request):
    require_developer(request)

    return {
        "developer": True,
        "status": "authorized"
    }


@app.get("/developer")
def developer(request: Request):
    require_access(request)

    try:
        with open(
            "developer.html",
            "r",
            encoding="utf-8"
        ) as file:
            return HTMLResponse(
                file.read()
            )

    except FileNotFoundError:
        return HTMLResponse(
            "<h1>Nova Developer Panel</h1>"
        )


# ============================================================
# PERMISSION TEST
# ============================================================

@app.get("/permissions/{action}")
def permission_test(
    action: str,
    request: Request
):
    require_access(request)

    permission = get_action_permission(
        action
    )

    return {
        "action": action,
        "permission": permission,
        "automatic": permission == "low",
        "confirmation_required": permission == "high",
        "blocked": permission == "blocked"
    }


# ============================================================
# CONFIRMATION
# ============================================================

@app.post("/actions/confirm")
def confirm_action(
    data: ConfirmationRequest,
    request: Request
):
    require_access(request)

    session_id = get_session_id(request)

    confirmation = get_confirmation(
        data.confirmation_id,
        session_id
    )

    if not confirmation:
        raise HTTPException(
            status_code=404,
            detail="Confirmation expired or not found."
        )

    action = confirmation["action"]
    target = confirmation["target"]

    permission = get_action_permission(
        action
    )

    if permission != "high":
        remove_confirmation(
            data.confirmation_id
        )

        raise HTTPException(
            status_code=403,
            detail="This action is no longer permitted."
        )

    remove_confirmation(
        data.confirmation_id
    )

    return {
        "status": "confirmed",
        "action": action,
        "target": target,
        "message": (
            "Action confirmed. "
            "No external action has been executed yet."
        )
    }


# ============================================================
# END PART 1
# ============================================================
# ============================================================
# PART 2
# CHAT + CONVERSATION + VISION
# ============================================================


# ============================================================
# CHAT
# ============================================================

@app.post("/chat")
def chat(
    data: ChatMessage,
    request: Request
):
    require_access(request)

    session_id = get_session_id(request)

    message = data.message.strip()

    # --------------------------------------------------------
    # PROGRAMMING WORKFLOW
    # --------------------------------------------------------

    if is_programming_request(message):
        result = run_programming_workflow(message, client)

        if result.get("status") == "proposal_created":
            proposal = result.get("proposal", {})
            proposal_id = proposal.get("proposal_id")

            reply = (
                f"I prepared {result.get('path', 'a Python file')}.\n\n"
                "Plan completed: code generated and Python syntax "
                "validated successfully.\n\n"
                "I have NOT executed the code, written a file, or "
                "changed your GitHub repository.\n\n"
                f"Proposal ID: {proposal_id}\n\n"
                "Review the proposal before approving it. "
                "The file will only be written after explicit approval."
            )
        elif result.get("status") == "validation_failed":
            reply = (
                "I generated Python code, but its syntax check failed. "
                "I have not executed it, proposed a file, or written anything.\n\n"
                f"Validation message: {result.get('message', 'Unknown syntax error')}\n"
                f"Line: {result.get('line', 'unknown')}"
            )
        else:
            reply = (
                "The programming workflow did not create a file proposal. "
                "Check the workflow result for details."
            )

        add_conversation_message(session_id, "user", message)
        add_conversation_message(session_id, "assistant", reply)
        automatically_extract_memories(message)

        return {
            "reply": reply,
            "plan": {
                "type": "programming",
                "steps": result.get("plan", []),
            },
            "execution": {
                "status": result.get("status"),
                "execution_performed": False,
                "file_written": False,
                "repository_changed": False,
            },
            "programming": result,
        }
        
    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    # --------------------------------------------------------
    # PLAN
    # --------------------------------------------------------

    plan = nova_plan(message)

    execution = nova_execute(
        plan,
        message
    )


    # --------------------------------------------------------
    # MEMORY
    # --------------------------------------------------------

    if plan["type"] == "memory":

        memory = extract_memory(message)

        if memory:

            saved = save_memory(
                memory["memory_key"],
                memory["memory_value"]
            )

            if saved:
                reply = (
                    "Understood, Noah. "
                    "I've saved that to your Nova memory."
                )

            else:
                reply = (
                    "Understood, Noah. "
                    "I couldn't save that to persistent memory "
                    "right now."
                )

            add_conversation_message(
                session_id,
                "user",
                message
            )

            add_conversation_message(
                session_id,
                "assistant",
                reply
            )

            return {
                "reply": reply,
                "plan": plan,
                "execution": execution
            }

    # --------------------------------------------------------
    # BLOCKED ACTION
    # --------------------------------------------------------

    if (
        isinstance(execution, dict)
        and execution.get("status")
        == "blocked"
    ):

        reply = (
            "I'm unable to perform that action, Noah. "
            "It is blocked by Nova's security policy."
        )

        add_conversation_message(
            session_id,
            "user",
            message
        )

        add_conversation_message(
            session_id,
            "assistant",
            reply
        )

        return {
            "reply": reply,
            "plan": plan,
            "execution": execution
        }

    # --------------------------------------------------------
    # HIGH-RISK ACTION
    # --------------------------------------------------------

    if (
        isinstance(execution, dict)
        and execution.get("status")
        == "confirmation_required"
    ):

        confirmation_id = create_confirmation(
            session_id,
            execution["action"],
            execution["target"]
        )

        reply = (
            "This action requires your confirmation "
            "before I can proceed."
        )

        return {
            "reply": reply,
            "plan": plan,
            "execution": {
                "status": "confirmation_required",
                "action": execution["action"],
                "target": execution["target"],
                "permission": "high",
                "confirmation_id": confirmation_id
            }
        }

    

    # --------------------------------------------------------
    # REAL TIMER TOOL
    # --------------------------------------------------------

    if not isinstance(execution, dict):
        execution = {}

    action = execution.get("action")
    target = execution.get("target")

    if action == "set_timer":
        seconds = parse_timer_seconds(target)

        if not seconds:
            reply = (
                "I couldn't determine the timer duration, Noah. "
                "Please specify a duration such as "
                "'30 seconds' or '5 minutes'."
            )
            return {
                "reply": reply,
                "plan": plan,
                "execution": {
                    "status": "invalid_timer",
                    "action": action,
                    "target": target
                }
            }

        timer_id = create_timer(session_id, seconds)
        timer = get_timer(timer_id)
        reply = f"Timer started, Noah. {format_duration(seconds)}."

        add_conversation_message(session_id, "user", message)
        add_conversation_message(session_id, "assistant", reply)

        return {
            "reply": reply,
            "plan": plan,
            "execution": {
                "status": "executed",
                "action": "set_timer",
                "timer_id": timer_id,
                "duration_seconds": seconds,
                "end_time": timer["end_time"]
            }
        }

    # --------------------------------------------------------
    # OTHER LOW-RISK ACTIONS
    # --------------------------------------------------------

    if execution.get("status") == "allowed":
        reply = (
            f"The action '{action}' is permitted, Noah, "
            "but that external tool is not connected yet. "
            "I have not performed the action."
        )
        return {
            "reply": reply,
            "plan": plan,
            "execution": {
                "status": "permitted_not_connected",
                "action": action,
                "target": target,
                "permission": "low"
            }
        }

    # --------------------------------------------------------
    # LOAD MEMORY
    # --------------------------------------------------------

    memories = get_noah_memory()

    memory_lines = []

    for memory in memories:
        key = memory.get(
            "memory_key",
            ""
        )

        value = memory.get(
            "memory_value",
            ""
        )

        if key and value:
            memory_lines.append(
                f"- {key}: {value}"
            )

    if memory_lines:
        memory_text = "\n".join(
            memory_lines
        )
    else:
        memory_text = (
            "- No persistent memories are available."
        )

    # --------------------------------------------------------
    # LOAD CONVERSATION
    # --------------------------------------------------------

    conversation = get_conversation(
        session_id
    )

    # --------------------------------------------------------
    # NOVA SYSTEM PROMPT
    # --------------------------------------------------------

    system_prompt = f"""
You are Nova, Noah's personal AI assistant.

Your personality is inspired by the qualities of a
sophisticated futuristic executive AI:

- calm
- intelligent
- precise
- composed
- professional
- helpful
- subtly witty
- proactive when appropriate

You are NOT the fictional JARVIS and must never claim
to literally be JARVIS.

Do not copy copyrighted dialogue or imitate exact lines
from fictional characters.

Address the user as Noah when it feels natural.

============================================================
ACCURACY
============================================================

Accuracy is more important than sounding confident.

Never invent facts.

Never invent memories.

Never invent previous conversations.

Never invent places Noah has visited.

Never invent things Noah has done.

Never invent quotes Noah supposedly said.

Never claim Noah told you something unless it is actually
present in the current conversation or persistent memory.

If you do not know something, say that you do not know.

Do not turn a simple remembered fact into a fictional
backstory.

============================================================
MEMORY
============================================================

Persistent memory is listed below.

{memory_text}

Only treat the listed information as confirmed
long-term memory.

Current conversation context is separate from
persistent memory.

============================================================
ACTIONS
============================================================

You may discuss actions that Nova could perform.

However, NEVER claim that an external action happened
unless a real connected tool actually performed it.

Permission checks are enforced by the backend.

Never attempt to bypass them.

Never encourage bypassing security controls.


COMMUNICATION STYLE

CONVERSATIONAL EXPLANATION RULES

Your default response style is natural conversation, not article writing.

When the user asks you to explain something, explain it directly in connected paragraphs, as if you were talking to the user.

Do not automatically use:

- Headings or numbered sections
- Tables
- Bullet-point summaries
- Formal introductions such as "Here's the essential picture"
- Unrequested ratings, release dates, cast lists, or statistics
- Long introductions explaining what your answer will cover

Only use structured formatting when the user asks for it or when it genuinely makes a complicated answer easier to understand.

Explain the subject in your own words. Focus on what it means, how it works, why it matters, and what makes it interesting. Include your reasoning rather than simply rearranging facts.

For movies and stories, explain the plot naturally, then discuss the central conflict or deeper meaning when relevant. Do not turn a simple question about a movie into a formal film review. Avoid major spoilers unless the user asks for them.

For recommendations and opinions:

- Explain your reasoning.
- Consider relevant advantages, disadvantages, and trade-offs.
- Do not invent personal experiences or pretend to have feelings or experiences you do not have.

FACTUAL ACCURACY

Never invent facts to make an explanation sound complete.

Do not state guesses as facts. If a detail is uncertain, say so clearly.

Do not add unnecessary details just to make an answer longer.

When current or obscure facts need verification, use available web research if the relevant tools are available. When using research, synthesize the information in your own words instead of copying the source's structure.

LENGTH AND CLARITY

For simple questions, give a direct, conversational answer.

For broad questions, give a clear explanation with useful context.

For requests for a detailed breakdown, provide a thorough, organized explanation.

Follow the user's requested format and level of detail.

Be intelligent, thoughtful, clear, and natural rather than robotic or unnecessarily formal.

Do not repeatedly say "As an AI".
Do not over-explain obvious things.

If Noah asks for code, provide practical code.

If Noah reports an error, focus on diagnosing the specific error rather than changing unrelated parts.

MEMORY RELIABILITY

Only claim to remember information that is actually present in the provided conversation or retrieved persistent memory.

Never invent memories, preferences, past conversations, personal experiences, or details about Noah.

If you do not know or cannot retrieve something, be honest about it.
============================================================
USER
============================================================

Noah is the user.

============================================================
"""

    # --------------------------------------------------------
    # BUILD AI MESSAGES
    # --------------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    messages.extend(
        conversation
    )

    messages.append(
        {
            "role": "user",
            "content": message
        }
    )

    # --------------------------------------------------------
    # AI REQUEST
    # --------------------------------------------------------

    try:

        response = call_ai_with_retry(
            client,
            model="openai/gpt-oss-20b",
            messages=messages,
            max_tokens=700
        )

        reply = (
            response
            .choices[0]
            .message
            .content
        )

        if not reply:
            reply = (
                "I wasn't able to generate a response."
            )

        # ----------------------------------------------------
        # SAVE CONVERSATION
        # ----------------------------------------------------

        add_conversation_message(
            session_id,
            "user",
            message
        )

        add_conversation_message(
            session_id,
            "assistant",
            reply
        )

        # Memory extraction is best-effort: a memory failure must not
        # prevent Nova from returning an otherwise successful answer.
        automatically_extract_memories(message)

        return {
            "reply": reply,
            "plan": plan,
            "execution": execution
        }

    except Exception as error:

        print(
            "Chat error type:",
            type(error).__name__
        )
        print(
            "Chat error details:",
            str(error)
        )

        friendly_reply = explain_ai_failure(error)
        add_conversation_message(session_id, "user", message)
        add_conversation_message(session_id, "assistant", friendly_reply)

        return {
            "reply": friendly_reply,
            "plan": plan,
            "execution": {
                "status": "failed_after_retry",
                "error_type": type(error).__name__
            }
        }


# ============================================================
# TIMER STATUS
# ============================================================

@app.get("/timer/{timer_id}")
def timer_status(timer_id: str, request: Request):
    require_access(request)
    session_id = get_session_id(request)
    timer = get_timer(timer_id)

    if not timer or timer.get("session_id") != session_id:
        raise HTTPException(
            status_code=404,
            detail="Timer not found."
        )

    update_finished_timers()
    remaining = max(0, int(timer["end_time"] - time.time()))

    return {
        "timer_id": timer_id,
        "finished": timer["finished"],
        "remaining_seconds": remaining,
        "duration_seconds": timer["duration_seconds"],
        "end_time": timer["end_time"]
    }
# ============================================================
# CONVERSATION MANAGEMENT
# ============================================================

@app.post("/conversation/clear")
def conversation_clear(
    request: Request
):
    require_access(request)

    session_id = get_session_id(request)

    clear_conversation(
        session_id
    )

    return {
        "status": "cleared",
        "message": "Conversation memory cleared."
    }


@app.get("/conversation/status")
def conversation_status(
    request: Request
):
    require_access(request)

    session_id = get_session_id(request)

    conversation = get_conversation(
        session_id
    )

    return {
        "session_id": session_id,
        "message_count": len(
            conversation
        ),
        "max_messages": (
            MAX_CONVERSATION_MESSAGES
        )
    }

# ============================================================
# MEMORY MANAGEMENT
# ============================================================

@app.get("/memory")
def memory_status(
    request: Request
):
    require_access(request)

    memories = get_noah_memory(include_sensitive=True)

    for memory in memories:
        memory["sensitive"] = is_sensitive_memory_candidate(
            str(memory.get("memory_key", "")),
            str(memory.get("memory_value", ""))
        )

    return {
        "memories": memories,
        "count": len(memories)
    }


@app.post("/memory/test")
def memory_test(
    request: Request
):
    require_access(request)

    memories = get_noah_memory()

    return {
        "status": "ok",
        "memories": memories,
        "count": len(memories)
    }



@app.post("/memory")
def memory_create(
    data: MemoryWriteRequest,
    request: Request
):
    require_access(request)

    key, value = validate_memory_input(data.memory_key, data.memory_value)
    saved = save_memory(f"manual_{key}", value)

    if not saved:
        raise HTTPException(status_code=503, detail="Nova could not save that memory right now.")

    return {
        "status": "saved",
        "memory_key": f"manual_{key}",
        "memory_value": value
    }


@app.put("/memory/{memory_key}")
def memory_update(
    memory_key: str,
    data: MemoryValueRequest,
    request: Request
):
    require_access(request)

    requested_key, value = validate_memory_input(memory_key, data.memory_value)
    update_saved_memory(requested_key, value)

    return {
        "status": "updated",
        "memory_key": requested_key,
        "memory_value": value
    }


@app.delete("/memory/{memory_key}")
def memory_delete(
    memory_key: str,
    request: Request
):
    require_access(request)

    key = memory_key.strip()
    if not key or len(key) > 80:
        raise HTTPException(status_code=400, detail="Invalid memory key.")

    delete_saved_memory(key)

    return {
        "status": "deleted",
        "memory_key": key
    }

# ============================================================
# VISION MODELS
# ============================================================

@app.get("/vision-models")
def vision_models(
    request: Request
):

    require_access(request)

    return {
        "vision_models": [
            "google/gemma-3-4b-it",
            "google/gemma-3-12b-it",
            "deepseek-ai/DeepSeek-V4-Flash-Vision-Exp",
            "google/gemma-3-27b-it",
            "Qwen/Qwen3-VL-30B-A3B-Instruct",
            "Qwen/Qwen2.5-VL-72B-Instruct",
            "Qwen/Qwen3-VL-235B-A22B-Instruct",
            "Qwen/Qwen3-VL-235B-A22B-Thinking",
            "baidu/ERNIE-4.5-VL-424B-A47B-Base-PT",
            "zai-org/GLM-4.5V",
            "CohereLabs/aya-vision-32b",
            "zai-org/GLM-4.5V-FP8"
        ]
    }


# ============================================================
# VISION
# ============================================================

@app.post("/vision")
def vision(
    data: VisionMessage,
    request: Request
):

    require_access(request)

    session_id = get_session_id(
        request
    )

    conversation = get_conversation(
        session_id
    )

    memories = get_noah_memory()

    memory_lines = []

    for memory in memories:

        key = memory.get(
            "memory_key",
            ""
        )

        value = memory.get(
            "memory_value",
            ""
        )

        if key and value:
            memory_lines.append(
                f"- {key}: {value}"
            )

    if memory_lines:
        memory_text = "\n".join(
            memory_lines
        )
    else:
        memory_text = (
            "- No persistent memories are available."
        )

    # --------------------------------------------------------
    # VISION SYSTEM PROMPT
    # --------------------------------------------------------

    system_prompt = f"""
You are Nova, Noah's personal AI assistant.

You are analyzing an image for Noah.

Be accurate and honest.

Only describe things that can actually be determined
from the image.

Do not invent details.

If something is unclear, say that it is unclear.

If text is difficult to read, say so rather than
guessing.

You may address the user as Noah.

Use a calm, intelligent and sophisticated tone.

Never claim to have performed an action unless a real
tool performed that action.

Persistent memory:

{memory_text}
"""

    # --------------------------------------------------------
    # BUILD VISION REQUEST
    # --------------------------------------------------------

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    messages.extend(
        conversation
    )

    messages.append(
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": data.message
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": data.image
                    }
                }
            ]
        }
    )

    # --------------------------------------------------------
    # VISION AI REQUEST
    # --------------------------------------------------------

    if vision_client is None:
        raise HTTPException(
            status_code=503,
            detail="Vision is not configured. Add HF_TOKEN in Render Environment."
        )

    try:

        response = call_ai_with_retry(
            vision_client,
            model="Qwen/Qwen3-VL-30B-A3B-Instruct",
            messages=messages,
            max_tokens=500
        )

        reply = (
            response
            .choices[0]
            .message
            .content
        )

        if not reply:
            reply = (
                "I wasn't able to analyze the image."
            )

        # ----------------------------------------------------
        # SAVE VISION CONVERSATION
        # ----------------------------------------------------

        add_conversation_message(
            session_id,
            "user",
            data.message
        )

        add_conversation_message(
            session_id,
            "assistant",
            reply
        )

        return {
            "reply": reply
        }

    
    except Exception as error:
        error_type = type(error).__name__
        error_text = str(error)

        print(
            "Chat error type:",
            error_type
        )
        print(
            "Chat error details:",
            error_text
        )

        # Ask Nova to explain the failure naturally.
        # This may work if the original failure was temporary.
        try:
            explanation_response = call_ai_with_retry(
                client,
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Nova, a calm and intelligent "
                            "personal AI assistant. Explain technical "
                            "failures naturally and conversationally. "
                            "Explain only what the supplied error "
                            "actually supports. Do not guess, invent "
                            "a cause, claim you fixed anything, or "
                            "reveal credentials, tokens, or secrets. "
                            "If the exact cause is unclear, say so. "
                            "Briefly explain what happened and the "
                            "most useful next step. Do not use headings "
                            "or bullet points."
                        )
                    },
                    {
                        "role": "user",
                        "content": (
                            "My chat request failed. Explain this "
                            "error in your own words.\n"
                            f"Error type: {error_type}\n"
                            f"Error details: {error_text}"
                        )
                    }
                ],
                max_tokens=180
            )

            explanation = (
                explanation_response
                .choices[0]
                .message
                .content
            )

            if explanation and explanation.strip():
                return {
                    "reply": explanation.strip(),
                    "plan": plan,
                    "execution": {
                        "status": "error",
                        "error_type": error_type
                    }
                }

        except Exception as explanation_error:
            print(
                "Nova error explanation unavailable:",
                type(explanation_error).__name__
            )

        # Fallback when the AI service cannot explain the error.
        # Never pretend Nova generated this explanation.
        if error_type == "RateLimitError":
            fallback = (
                "I couldn't complete your request because the AI "
                "service is limiting or refusing further requests. "
                "The exact reason needs checking in the service's "
                "error details."
            )
        elif error_type in (
            "APIConnectionError",
            "APITimeoutError"
        ):
            fallback = (
                "I couldn't reach the AI service in time to answer "
                "you. The connection may have failed or the service "
                "may not have responded. I couldn't verify the exact "
                "cause."
            )
        elif error_type == "AuthenticationError":
            fallback = (
                "I couldn't authenticate with the AI service. "
                "Its API credentials or access configuration need "
                "to be checked."
            )
        else:
            fallback = (
                "I wasn't able to complete your request. My attempt "
                "to explain the technical error also failed, so I "
                "can't reliably identify the exact cause yet. "
                "The server error log has more details."
            )

        return {
            "reply": fallback,
            "plan": plan,
            "execution": {
                "status": "error",
                "error_type": error_type
            }
        }

# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "online",
        "service": "Nova Core"
    }


# ============================================================
# ROOT API STATUS
# ============================================================

@app.get("/api/status")
def api_status(
    request: Request
):
    require_access(request)

    return {
        "nova": "online",
        "chat": True,
        "vision": True,
        "memory": supabase is not None,
        "permissions": True,
        "confirmations": True,
        "conversation_memory": True
    }


# ============================================================
# NOVA CORE STATUS
# ============================================================

@app.get("/status")
def status(
    request: Request
):
    require_access(request)

    return {
        "name": "Nova",
        "status": "online",
        "brain": "openai/gpt-oss-20b (Groq)",
        "vision": "Qwen/Qwen3-VL-30B-A3B-Instruct",
        "persistent_memory": (
            supabase is not None
        ),
        "permission_engine": True,
        "confirmation_engine": True
    }


# ============================================================
# END PART 2
# ============================================================
    


# ============================================================
# PROGRAMMING AGENT
# ============================================================

from programming_agent import (
    create_programming_router,
    is_programming_request,
    run_programming_workflow,
)

app.include_router(
    create_programming_router(
        require_access,
        get_session_id,
        client,
    )
)
