"""Gift Finder web API.   Run: uv run uvicorn app:app --reload"""
import logging
import os
import threading
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from openai import OpenAIError, RateLimitError
from pydantic import BaseModel, Field

import bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("giftfinder")

BASE = Path(__file__).parent
SESSION_TTL = 30 * 60          # forget a conversation after 30 minutes idle
MAX_USER_TURNS = 30            # messages per conversation
RATE_LIMIT = 15                # requests ...
RATE_WINDOW = 60               # ... per this many seconds, per visitor

app = FastAPI(title="Toy Gift Shop - Gift Finder")

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins,
                   allow_methods=["GET", "POST"], allow_headers=["*"])

_lock = threading.Lock()
_sessions = {}                       # session_id -> {"messages": [...], "last": ts, "turns": n}
_hits = defaultdict(deque)           # visitor -> recent request timestamps


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    session_id: str | None = None


class ChatOut(BaseModel):
    session_id: str
    reply: str


def _visitor(request: Request):
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def _check_rate(visitor):
    now = time.time()
    with _lock:
        q = _hits[visitor]
        while q and now - q[0] > RATE_WINDOW:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            raise HTTPException(429, "You are sending messages too quickly. Please wait a moment.")
        q.append(now)


def _get_session(session_id):
    now = time.time()
    with _lock:
        for sid in [s for s, v in _sessions.items() if now - v["last"] > SESSION_TTL]:
            del _sessions[sid]
        if session_id and session_id in _sessions:
            sess = _sessions[session_id]
        else:
            session_id = uuid.uuid4().hex
            sess = {"messages": bot.new_conversation(), "last": now, "turns": 0}
            _sessions[session_id] = sess
        sess["last"] = now
        return session_id, sess



def _error_text(e):
    """The provider's own explanation (never contains your API key)."""
    resp = getattr(e, "response", None)
    return getattr(resp, "text", None) or str(e)

@app.get("/health")
def health():
    return {"status": "ok", "model": bot.MODEL, "products": len(bot.CATALOG)}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, request: Request):
    text = body.message.strip()
    if not text:
        raise HTTPException(400, "Please type a message.")
    _check_rate(_visitor(request))

    session_id, sess = _get_session(body.session_id)
    if sess["turns"] >= MAX_USER_TURNS:
        raise HTTPException(400, "This chat is getting long. Please refresh to start a new one.")

    messages = sess["messages"]
    checkpoint = len(messages)
    messages.append({"role": "user", "content": text})
    try:
        reply = bot.run_turn(messages)
    except RateLimitError as e:
        del messages[checkpoint:]
        log.error("RATE LIMIT from AI provider: %s", _error_text(e))
        raise HTTPException(429, "We are getting a lot of questions right now. Please try again in a minute.")
    except OpenAIError as e:
        del messages[checkpoint:]    # keep history clean so the visitor can retry
        log.error("AI provider error: %s", _error_text(e))
        raise HTTPException(503, "Sorry, the gift finder is busy right now. Please try again in a moment.")
    sess["turns"] += 1
    log.info("session=%s user=%r bot=%r", session_id[:8], text, reply[:200])
    return ChatOut(session_id=session_id, reply=reply)


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")