"""FRIDAY's kitchen: a small FastAPI server between the chat page and the model."""
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
import json
import os
import random
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv  # <--- ADD THIS LINE
load_dotenv()

app = FastAPI(title="FRIDAY")

# TODO 1: CORS so the page on :5500 may call the kitchen on :8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_URL = os.environ.get(
    "MODEL_BASE_URL", "http://localhost:11434/v1").rstrip("/") + "/chat/completions"
TIMEOUT = 10
BUDGET = 20
RETRYABLE = {429, 500, 502, 503, 504}


class ChatIn(BaseModel):
    # TODO 3: 1 to 2,000 characters -> FastAPI answers 422 otherwise
    message: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health():
    # TODO 2: exactly {"ok": True}
    return {"ok": True}


def call_model(message):
    """One request to the model. Returns (status, reply_text, retry_after)."""
    body = {"model": os.environ.get("FRIDAY_MODEL", ""), "messages": [
        {"role": "user", "content": message}]}
    request = urllib.request.Request(
        MODEL_URL,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ.get("MODEL_API_KEY", ""),
        },
        method="POST",
    )
    try:
        # TODO 5: always pass a timeout
        with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
            data = json.load(reply)
        return 200, data["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as error:
        # --- DEBUG PRINT ADDED HERE ---
        print(f"\n❌ GROQ ERROR: {error.code} - {error.read().decode()}\n")
        return error.code, "", error.headers.get("Retry-After")
    except (urllib.error.URLError, TimeoutError) as e:
        # --- DEBUG PRINT ADDED HERE ---
        print(f"\n❌ NETWORK ERROR: {e}\n")
        return 504, "", None
    except (KeyError, IndexError, ValueError):
        return 502, "", None


def wait_seconds(attempt, retry_after=None):
    """How long to wait before the next try."""
    if retry_after is not None:
        try:
            return float(retry_after)
        except ValueError:
            pass
    # TODO 4: exponential backoff with jitter, capped at 30
    return min(30, 2 ** attempt) + random.uniform(0, 1)


def ask_model(message, sleep=time.sleep):
    """Ask the model, retrying what can pass with time. Returns reply text or None."""
    deadline = time.monotonic() + BUDGET
    waited = 0.0
    attempt = 0
    while True:
        status, text, retry_after = call_model(message)
        # TODO 6: the retry loop
        if status == 200:
            return text
        if status not in RETRYABLE:
            return None
        wait = wait_seconds(attempt, retry_after)
        if waited + wait > BUDGET or time.monotonic() + wait > deadline:
            return None
        sleep(wait)
        waited += wait
        attempt += 1


@app.post("/chat")
def chat(body: ChatIn):
    reply = ask_model(body.message)
    if reply is None:
        # TODO 7: plain 503 when the model gave up
        raise HTTPException(
            status_code=503, detail="FRIDAY's busy. Try again in a minute.")
    return {"reply": reply}
