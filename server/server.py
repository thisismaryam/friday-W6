"""FRIDAY's kitchen: a small FastAPI server between the chat page and the model."""
import json
import os
import random
import time
import urllib.error
import urllib.request

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="FRIDAY")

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
    message: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health():
    return {"ok": True}


def call_model(message):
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
        with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
            data = json.load(reply)
        return 200, data["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as error:
        return error.code, "", error.headers.get("Retry-After")
    except (urllib.error.URLError, TimeoutError):
        return 504, "", None
    except (KeyError, IndexError, ValueError):
        return 502, "", None


def wait_seconds(attempt, retry_after=None):
    if retry_after is not None:
        try:
            return float(retry_after)
        except ValueError:
            pass
    return min(30, 2 ** attempt) + random.uniform(0, 1)


def ask_model(message, sleep=time.sleep):
    deadline = time.monotonic() + BUDGET
    waited = 0.0
    attempt = 0
    while True:
        status, text, retry_after = call_model(message)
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
        raise HTTPException(
            status_code=503, detail="FRIDAY's busy. Try again in a minute.")
    return {"reply": reply}
