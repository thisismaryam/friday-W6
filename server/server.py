"""FRIDAY's kitchen: a small FastAPI server between the chat page and the model."""
import http.client
import json
import math
import os
import random
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI(title="FRIDAY")

# TODO 1: CORS so the page on :5500 may call the kitchen on :8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_DEFAULT_BASE_URL = "http://localhost:11434/v1"
_INITIAL_MODEL_URL = (
    os.environ.get("MODEL_BASE_URL") or _DEFAULT_BASE_URL
).rstrip("/") + "/chat/completions"
MODEL_URL = _INITIAL_MODEL_URL
TIMEOUT = 10
BUDGET = 20
MAX_ATTEMPTS = 10
RETRYABLE = {429, 500, 502, 503, 504}


def _get_model_url():
    """Return MODEL_URL, re-reading MODEL_BASE_URL unless MODEL_URL was overridden."""
    if MODEL_URL != _INITIAL_MODEL_URL:
        return MODEL_URL
    base = os.environ.get("MODEL_BASE_URL") or _DEFAULT_BASE_URL
    return base.rstrip("/") + "/chat/completions"


def _is_retryable(status):
    """Return True only for 429 and 5xx statuses."""
    return status == 429 or 500 <= status <= 599


class ChatIn(BaseModel):
    # TODO 3: 1 to 2,000 characters -> FastAPI answers 422 otherwise
    message: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health():
    # TODO 2: exactly {"ok": True}
    return {"ok": True}


def call_model(message):
    """One request to the model. Returns (status, reply_text, retry_after)."""
    body = {
        "model": os.environ.get("FRIDAY_MODEL", ""),
        "messages": [{"role": "user", "content": message}],
    }
    request = urllib.request.Request(
        _get_model_url(),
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
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            return 502, "", None
        return 200, content, None
    except urllib.error.HTTPError as error:
        retry_after = error.headers.get("Retry-After") if error.headers else None
        return error.code, "", retry_after
    except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
        return 504, "", None
    except (KeyError, IndexError, ValueError, TypeError):
        return 502, "", None


def wait_seconds(attempt, retry_after=None):
    """How long to wait before the next try."""
    if retry_after is not None:
        try:
            parsed = float(retry_after)
            if math.isfinite(parsed):
                return max(0.0, parsed)
        except (TypeError, ValueError):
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
        if not _is_retryable(status):
            return None
        if attempt + 1 >= MAX_ATTEMPTS:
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
