"""NOVA 2.0 FastAPI entry point. Run with: uvicorn main_v2:app --host 0.0.0.0 --port 8000"""
from __future__ import annotations

import base64
import hmac
import re
import secrets
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from nova_v2.brain import Brain, explicit_memory_from_message
from nova_v2.config import settings
from nova_v2.store import Store


ROOT = Path(__file__).resolve().parent
store = Store(settings.database_path)
brain = Brain(store)
app = FastAPI(title=settings.app_name, version="2.0.0")


class AuthRequest(BaseModel):
    key: str = Field(min_length=1, max_length=500)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class VisionRequest(BaseModel):
    message: str = Field(default="Describe this image.", max_length=4000)
    image: str = Field(min_length=1, max_length=12_000_000)


class MemoryRequest(BaseModel):
    key: str = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    value: str = Field(min_length=1, max_length=1000)


def session_id(request: Request) -> str:
    value = request.cookies.get("nova_session", "")
    if not re.fullmatch(r"[a-f0-9-]{36}", value):
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    return value


def require_access(request: Request) -> str:
    if not settings.access_key:
        raise HTTPException(status_code=503, detail="NOVA_ACCESS_KEY is not configured.")
    supplied = request.cookies.get("nova_access", "")
    if not hmac.compare_digest(supplied, settings.access_key):
        raise HTTPException(status_code=401, detail="Unauthorized.")
    return session_id(request)


def require_developer(request: Request) -> None:
    supplied = request.headers.get("X-Developer-Key", "")
    if not settings.developer_key or not hmac.compare_digest(supplied, settings.developer_key):
        raise HTTPException(status_code=403, detail="Developer access denied.")


def page(filename: str) -> HTMLResponse:
    path = ROOT / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Page not found.")
    return HTMLResponse(path.read_text(encoding="utf-8"))


@app.get("/health")
def health():
    return {"status": "online", "service": settings.app_name, "version": "2.0.0"}


@app.get("/")
def home(request: Request):
    try:
        require_access(request)
    except HTTPException:
        return RedirectResponse("/login", status_code=303)
    return page("index.html")


@app.get("/login")
def login_page():
    return page("login.html")


@app.post("/auth")
def authenticate(data: AuthRequest):
    if not settings.access_key:
        raise HTTPException(status_code=503, detail="NOVA_ACCESS_KEY is not configured.")
    if not hmac.compare_digest(data.key, settings.access_key):
        raise HTTPException(status_code=401, detail="Invalid access key.")
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        "nova_access", settings.access_key, httponly=True,
        secure=settings.cookie_secure, samesite="strict", max_age=604800,
    )
    response.set_cookie(
        "nova_session", str(uuid.uuid4()), httponly=True,
        secure=settings.cookie_secure, samesite="strict", max_age=604800,
    )
    return response


@app.post("/chat")
def chat(data: ChatRequest, request: Request):
    sid = require_access(request)
    memory = explicit_memory_from_message(data.message)
    if memory:
        store.remember(*memory)
        return {"reply": "I've saved that as a memory.", "memory_saved": True}
    try:
        return {"reply": brain.reply(sid, data.message)}
    except Exception as exc:
        # Keep provider details in server logs; never expose keys or raw exception data.
        print("NOVA chat failure:", type(exc).__name__, str(exc)[:500])
        raise HTTPException(status_code=502, detail="NOVA could not get a response from its AI provider.") from exc


@app.post("/vision")
def vision(data: VisionRequest, request: Request):
    sid = require_access(request)
    match = re.fullmatch(r"data:(image/(?:png|jpeg|webp|gif));base64,([A-Za-z0-9+/=\r\n]+)", data.image)
    if not match:
        raise HTTPException(status_code=400, detail="Use a PNG, JPEG, WEBP, or GIF data URL.")
    try:
        encoded_image = re.sub(r"\\s+", "", match.group(2))\n        raw = base64.b64decode(encoded_image, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="The image data is invalid.") from exc
    if not raw or len(raw) > settings.max_image_bytes:
        raise HTTPException(status_code=413, detail="Image must be smaller than 8 MB.")
    try:
        return {"reply": brain.vision_reply(sid, data.message, data.image)}
    except Exception as exc:
        print("NOVA vision failure:", type(exc).__name__, str(exc)[:500])
        raise HTTPException(status_code=502, detail="NOVA could not analyze the image. Check the configured vision model.") from exc


@app.get("/conversation/status")
def conversation_status(request: Request):
    sid = require_access(request)
    return {"message_count": len(store.history(sid, 1000)), "max_messages": settings.max_history_messages}


@app.post("/conversation/clear")
def conversation_clear(request: Request):
    sid = require_access(request)
    store.clear_history(sid)
    return {"status": "cleared"}


@app.get("/memory")
def memory_list(request: Request):
    require_access(request)
    items = store.memories()
    return {"memories": items, "count": len(items), "storage": "sqlite"}


@app.post("/memory")
def memory_add(data: MemoryRequest, request: Request):
    require_access(request)
    store.remember(data.key.strip(), data.value.strip())
    return {"status": "saved", "memory_key": data.key}


@app.delete("/memory/{memory_id}")
def memory_delete(memory_id: int, request: Request):
    require_access(request)
    if not store.forget(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"status": "deleted", "id": memory_id}


@app.get("/status")
def status(request: Request):
    require_access(request)
    return {
        "name": settings.app_name,
        "version": "2.0.0",
        "brain": brain.status(),
        "persistent_memory": True,
        "memory_backend": "sqlite",
        "conversation_storage": "sqlite",
        "vision_configured": brain.client is not None,
        "authentication": True,
    }


@app.get("/developer")
def developer_page(request: Request):
    require_access(request)
    require_developer(request)
    return page("developer.html")


@app.get("/developer/status")
def developer_status(request: Request):
    require_access(request)
    require_developer(request)
    return {"developer": True, "status": "authorized", "brain": brain.status()}
