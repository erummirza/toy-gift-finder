"""Tests for the web API. The AI model is replaced by a fake, so no key or internet is needed."""
import logging
import os
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi.testclient import TestClient

import app as appmod
import bot

calls = []

def fake_run_turn(messages):
    calls.append(len(messages))
    reply = "Try the Build-a-Dino Construction Set"
    messages.append({"role": "assistant", "content": reply})
    return reply

bot.run_turn = fake_run_turn
logging.disable(logging.CRITICAL)  # keep test output clean
client = TestClient(appmod.app)

def check(label, ok):
    print(("PASS" if ok else "FAIL"), "-", label)
    return bool(ok)

results = []
r = client.get("/health")
results.append(check("health endpoint works", r.status_code == 200 and r.json()["products"] == 12))

r = client.get("/")
results.append(check("chat page is served", r.status_code == 200 and "Gift Finder" in r.text))

r = client.post("/chat", json={"message": "hello"})
sid = r.json()["session_id"]
results.append(check("first chat returns reply + session id", r.status_code == 200 and sid and r.json()["reply"]))

r = client.post("/chat", json={"message": "6 years, dinosaurs", "session_id": sid})
results.append(check("same session keeps history", r.json()["session_id"] == sid and calls[-1] > calls[0]))

results.append(check("empty message rejected", client.post("/chat", json={"message": ""}).status_code == 422))
results.append(check("whitespace message rejected", client.post("/chat", json={"message": "   "}).status_code == 400))
results.append(check("too-long message rejected", client.post("/chat", json={"message": "x" * 501}).status_code == 422))

appmod._hits.clear()
codes = [client.post("/chat", json={"message": "hi"}).status_code for _ in range(appmod.RATE_LIMIT + 2)]
results.append(check("rate limit kicks in (429)", 429 in codes and codes[0] == 200))
appmod._hits.clear()

from openai import OpenAIError
def failing(messages):
    raise OpenAIError("boom")
bot.run_turn = failing
r = client.post("/chat", json={"message": "hi", "session_id": sid})
results.append(check("model failure gives friendly 503", r.status_code == 503 and "try again" in r.json()["detail"].lower()))
msgs = appmod._sessions[sid]["messages"]
results.append(check("failed turn is rolled back from history", msgs[-1]["role"] == "assistant"))

print(f"\n{sum(results)}/{len(results)} passed")
