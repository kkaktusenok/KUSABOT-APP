import json
import logging
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated, Literal

import httpx
import psutil
from fastapi import FastAPI, HTTPException
from fastapi import Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

logger = logging.getLogger("kusabot")

# ===============================
# Settings
# ===============================

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3.2:1b")
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")
# Only the most recent messages are sent to the model, so long chats
# do not overflow its context window.
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "20"))

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Chat ids become file names, so anything that could form a path is rejected.
CHAT_ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"

# ===============================
# App
# ===============================

app = FastAPI(title="KUSABOT API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


def ollama_client() -> httpx.AsyncClient:
    # A local model may need minutes to load, but the connection itself is fast.
    timeout = httpx.Timeout(300, connect=5)
    return httpx.AsyncClient(base_url=OLLAMA_BASE_URL, timeout=timeout)


# ===============================
# Schemas
# ===============================


class LLMMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[LLMMessage] = Field(min_length=1)
    model: str | None = None


class StoredMessage(BaseModel):
    role: Literal["user", "bot"]
    text: str
    error: bool = False


class Chat(BaseModel):
    id: str = Field(pattern=CHAT_ID_PATTERN)
    title: str = ""
    messages: list[StoredMessage] = []


ChatId = Annotated[str, PathParam(pattern=CHAT_ID_PATTERN)]

# ===============================
# System stats
# ===============================


@app.get("/system_stats")
async def system_stats():
    vmem = psutil.virtual_memory()
    proc = psutil.Process(os.getpid())

    return {
        "global": {
            "cpu": psutil.cpu_percent(interval=None),
            "ram_pct": vmem.percent,
            "ram_gb": f"{round(vmem.used / (1024**3), 1)}/{round(vmem.total / (1024**3), 1)} GB",
        },
        "app": {
            "cpu": proc.cpu_percent(interval=None),
            "ram_gb": f"{round(proc.memory_info().rss / (1024**3), 2)} GB",
        },
    }


# ===============================
# Models
# ===============================


@app.get("/models")
async def get_models() -> list[str]:
    """Models pulled into Ollama, with the default one first."""
    try:
        async with ollama_client() as client:
            r = await client.get("/api/tags")
        r.raise_for_status()
        names = [m["name"] for m in r.json().get("models", [])]
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Ollama unavailable: {e}")
    return sorted(names, key=lambda n: (n != DEFAULT_MODEL, n))


# ===============================
# Generate (Ollama)
# ===============================


def event(**data) -> str:
    return json.dumps(data, ensure_ascii=False) + "\n"


@app.post("/generate")
async def generate(request: ChatRequest):
    """Stream the reply as NDJSON: {"token"} lines, then {"done"} or {"error"}."""
    payload = {
        "model": request.model or DEFAULT_MODEL,
        "messages": [m.model_dump() for m in request.messages[-MAX_HISTORY:]],
        "stream": True,
    }

    async def stream() -> AsyncIterator[str]:
        try:
            async with (
                ollama_client() as client,
                client.stream("POST", "/api/chat", json=payload) as r,
            ):
                if r.status_code != 200:
                    body = (await r.aread()).decode(errors="replace")
                    yield event(error=f"Ollama error {r.status_code}: {body}")
                    return
                async for line in r.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if "error" in data:
                        yield event(error=data["error"])
                        return
                    token = data.get("message", {}).get("content", "")
                    if token:
                        yield event(token=token)
                    if data.get("done"):
                        yield event(done=True)
                        return
                yield event(error="Ollama closed the connection early")
        except httpx.HTTPError as e:
            yield event(error=f"Ollama unavailable: {e}")
        except json.JSONDecodeError:
            yield event(error="Invalid response from Ollama")

    return StreamingResponse(stream(), media_type="application/x-ndjson")


# ===============================
# Chats
# ===============================


def chat_path(chat_id: str) -> Path:
    return DATA_DIR / f"{chat_id}.json"


@app.get("/get_chats")
async def get_chats() -> list[Chat]:
    chats = []
    for f in DATA_DIR.glob("*.json"):
        if f.name == "models.json":  # left over from older versions
            continue
        try:
            chats.append(Chat.model_validate_json(f.read_text(encoding="utf-8")))
        except (ValueError, OSError) as e:
            logger.warning("Skipping unreadable chat %s: %s", f.name, e)
    return sorted(chats, key=lambda c: c.id, reverse=True)


@app.post("/save_chat")
async def save_chat(chat: Chat):
    chat_path(chat.id).write_text(chat.model_dump_json(indent=2), encoding="utf-8")
    return {"ok": True}


@app.delete("/delete_chat/{chat_id}")
async def delete_chat(chat_id: ChatId):
    path = chat_path(chat_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Chat not found")
    path.unlink()
    return {"ok": True}
