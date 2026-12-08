"""Gift Finder web API (stateless: works on Vercel, Render or any host).
Run locally:  uv run uvicorn app:app --reload

The browser keeps the conversation and sends it with every message, so the server
needs no memory between requests.
"""
import logging
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from openai import OpenAIError, RateLimitError
from pydantic import BaseModel, Field

import bot
from shop_info import has_contact

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("giftfinder")

BASE = Path(__file__).parent
MAX_HISTORY = 20               # most recent messages the server will use
RATE_LIMIT = 15                # requests ...
RATE_WINDOW = 60               # ... per this many seconds, per visitor (best effort)

app = FastAPI(title="Toy Gift Shop - Gift Finder")

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins,
                   allow_methods=["GET", "POST"], allow_headers=["*"])

_lock = threading.Lock()
_hits = defaultdict(deque)     # visitor -> recent request timestamps (per server instance)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field(default_factory=list)


class ChatOut(BaseModel):
    reply: str


def _visitor(request: Request):
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def _check_rate(visitor):
    # Best effort only: on serverless hosts each instance has its own counter.
    now = time.time()
    with _lock:
        q = _hits[visitor]
        while q and now - q[0] > RATE_WINDOW:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            raise HTTPException(429, "You are sending messages too quickly. Please wait a moment.")
        q.append(now)


def _error_text(e):
    """The provider's own explanation (never contains your API key)."""
    resp = getattr(e, "response", None)
    return getattr(resp, "text", None) or str(e)


def _build_messages(history, text):
    turns = [{"role": t.role, "content": t.content} for t in history[-MAX_HISTORY:]]
    while turns and turns[0]["role"] != "user":   # conversation must start with the customer
        turns.pop(0)
    return bot.new_conversation() + turns + [{"role": "user", "content": text}]


@app.get("/health")
def health():
    return {"status": "ok", "model": bot.MODEL, "products": len(bot.CATALOG),
            "tools": [t["function"]["name"] for t in bot.TOOLS],
            "contact_configured": has_contact(bot.SHOP)}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, request: Request):
    text = body.message.strip()
    if not text:
        raise HTTPException(400, "Please type a message.")
    _check_rate(_visitor(request))

    messages = _build_messages(body.history, text)
    try:
        reply = bot.run_turn(messages)
    except RateLimitError as e:
        log.error("RATE LIMIT from AI provider: %s", _error_text(e))
        raise HTTPException(429, "We are getting a lot of questions right now. Please try again in a minute.")
    except OpenAIError as e:
        log.error("AI provider error: %s", _error_text(e))
        raise HTTPException(503, "Sorry, the gift finder is busy right now. Please try again in a moment.")
    log.info("user=%r bot=%r", text, reply[:200])
    return ChatOut(reply=reply)


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")
