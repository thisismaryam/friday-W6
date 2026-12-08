"""Tests for FRIDAY's kitchen. They never touch the network: the model is always a fake (deck 5, "A stand-in").

Run them from the top folder of your repo (the one that holds server/ and tests/):

    python -m pytest

python -m pytest, not plain pytest: it puts the top folder on Python's path, so "from server import server" finds
server/server.py. Each test names the TODO it is waiting for. Add tests of your own below: the m4 list asks for more.
"""
import io
import json
import urllib.error

from fastapi.testclient import TestClient

from server import server   # your own file, server/server.py, imported like any package

client = TestClient(server.app)   # a pretend page: it orders from the kitchen with no network at all


def fake_model(*replies):
    """A fake call_model that answers with each (status, text, retry_after) in turn, and counts its calls."""
    calls = []

    def call(message):
        calls.append(message)
        return replies[min(len(calls), len(replies)) - 1]
    return call, calls


def no_sleep(seconds):
    """A fake clock: remembers each wait instead of really waiting."""
    no_sleep.waits.append(seconds)


def test_health_answers_ok():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"ok": True}, f"TODO 2 in server/server.py: GET /health should answer exactly {{'ok': True}}, but it answered {r.json()}."


def test_a_good_message_gets_the_model_reply(monkeypatch):
    monkeypatch.setattr(server, "ask_model", lambda message: "Hi, I'm FRIDAY.")   # swap the real model for a fake
    r = client.post("/chat", json={"message": "hello"})
    assert r.status_code == 200 and r.json() == {"reply": "Hi, I'm FRIDAY."}, f"POST /chat should answer 200 with the model's reply, but it answered {r.status_code} {r.json()}."


def test_an_empty_message_gets_422(monkeypatch):
    monkeypatch.setattr(server, "ask_model", lambda message: "should not be asked")
    r = client.post("/chat", json={"message": ""})
    assert r.status_code == 422, f"TODO 3 in server/server.py: an empty message should get 422, but it got {r.status_code}. Use Field(min_length=1, max_length=2000)."


def test_a_message_over_2000_characters_gets_422(monkeypatch):
    monkeypatch.setattr(server, "ask_model", lambda message: "should not be asked")
    r = client.post("/chat", json={"message": "x" * 2001})
    assert r.status_code == 422, f"TODO 3 in server/server.py: a 2,001-character message should get 422, but it got {r.status_code}."


def test_a_body_without_message_gets_422():
    r = client.post("/chat", json={"text": "hello"})
    assert r.status_code == 422, f"ChatIn needs a field called message: a body without it should get 422, but it got {r.status_code}."


def test_when_the_model_gives_up_chat_answers_503(monkeypatch):
    monkeypatch.setattr(server, "ask_model", lambda message: None)   # a fake that always gives up
    r = client.post("/chat", json={"message": "hello"})
    assert r.status_code == 503, f"TODO 7 in server/server.py: when ask_model gives up, /chat should answer 503, but it answered {r.status_code}."


def test_the_page_on_door_5500_may_call_the_kitchen():
    r = client.options("/chat", headers={"Origin": "http://localhost:5500", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5500", "TODO 1 in server/server.py: add CORSMiddleware with allow_origins=[\"http://localhost:5500\"], or the browser blocks your page."


def test_waits_grow_and_stop_at_the_cap():
    waits = [server.wait_seconds(attempt) for attempt in range(8)]
    assert 1 <= waits[0] <= 2 and 2 <= waits[1] <= 3 and 4 <= waits[2] <= 5, f"TODO 4 in server/server.py: waits should be about 1, 2, 4 seconds plus up to 1 of jitter, but they were {waits[:3]}."
    assert all(30 <= w <= 31 for w in waits[5:]), f"TODO 4: no wait may pass the 30-second cap (plus jitter), but the later waits were {waits[5:]}."
    assert server.wait_seconds(0, retry_after="7") == 7.0, "Retry-After from the model wins: wait_seconds(0, '7') should be 7.0."


def test_a_429_is_retried_until_the_model_answers(monkeypatch):
    call, calls = fake_model((429, "", None), (429, "", None), (200, "at last", None))
    monkeypatch.setattr(server, "call_model", call)
    no_sleep.waits = []
    reply = server.ask_model("hello", sleep=no_sleep)
    assert reply == "at last" and len(calls) == 3, f"TODO 6 in server/server.py: two 429s then a 200 should give 'at last' after 3 calls, but got {reply!r} after {len(calls)} calls."
    assert len(no_sleep.waits) == 2 and no_sleep.waits[1] > no_sleep.waits[0], f"TODO 6: it should wait between tries, longer each time, but waited {no_sleep.waits}."


def test_a_400_is_never_retried(monkeypatch):
    for status in (400, 401):
        call, calls = fake_model((status, "", None), (200, "too late", None))
        monkeypatch.setattr(server, "call_model", call)
        no_sleep.waits = []
        reply = server.ask_model("hello", sleep=no_sleep)
        assert reply is None and len(calls) == 1, f"TODO 6 in server/server.py: a {status} can't pass with time, so ask once and give up (None), but it called {len(calls)} times and got {reply!r}."


def test_a_model_that_keeps_failing_is_given_up_on(monkeypatch):
    call, calls = fake_model((503, "", None))
    monkeypatch.setattr(server, "call_model", call)
    no_sleep.waits = []
    reply = server.ask_model("hello", sleep=no_sleep)
    assert reply is None, f"TODO 6 in server/server.py: a model that always says 503 should end in None (give up), but got {reply!r}."
    assert 2 <= len(calls) <= 10 and sum(no_sleep.waits) <= server.BUDGET, f"TODO 6: retry a few times inside the {server.BUDGET}-second budget, but it called {len(calls)} times and waited {sum(no_sleep.waits):.0f} s."


def test_every_model_call_has_a_timeout(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout=None):
        seen["timeout"] = timeout
        raise urllib.error.URLError("no network in tests")
    monkeypatch.setattr(server.urllib.request, "urlopen", fake_urlopen)
    status, text, retry_after = server.call_model("hello")
    assert seen.get("timeout"), "TODO 5 in server/server.py: urlopen was called with no timeout, so a silent model could hang FRIDAY forever. Pass timeout=TIMEOUT."
    assert status == 504, f"a call that gets no answer should come back as status 504 (worth retrying), but it was {status}."


def test_a_2000_character_message_is_accepted(monkeypatch):
    monkeypatch.setattr(server, "ask_model", lambda message: "ok")
    r = client.post("/chat", json={"message": "x" * 2000})
    assert r.status_code == 200 and r.json() == {"reply": "ok"}


def test_5xx_and_timeout_are_retried_until_model_answers(monkeypatch):
    for transient in (500, 502, 504):
        call, calls = fake_model((transient, "", None), (200, "recovered", None))
        monkeypatch.setattr(server, "call_model", call)
        no_sleep.waits = []
        reply = server.ask_model("hello", sleep=no_sleep)
        assert reply == "recovered" and len(calls) == 2
        assert len(no_sleep.waits) == 1


def test_non_retryable_4xx_are_never_retried(monkeypatch):
    for status in (403, 404):
        call, calls = fake_model((status, "", None), (200, "too late", None))
        monkeypatch.setattr(server, "call_model", call)
        no_sleep.waits = []
        reply = server.ask_model("hello", sleep=no_sleep)
        assert reply is None and len(calls) == 1
        assert no_sleep.waits == []


def test_call_model_returns_reply_from_fake_response(monkeypatch):
    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    payload = json.dumps({"choices": [{"message": {"content": "hello from fake"}}]}).encode()
    seen = {}

    def fake_urlopen(request, timeout=None):
        seen["timeout"] = timeout
        return FakeResponse(payload)

    monkeypatch.setattr(server.urllib.request, "urlopen", fake_urlopen)
    status, text, retry_after = server.call_model("hello")
    assert seen.get("timeout")
    assert (status, text, retry_after) == (200, "hello from fake", None)


def test_call_model_handles_http_error_with_retry_after(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            "http://example.invalid/chat/completions",
            429,
            "Too Many Requests",
            {"Retry-After": "4"},
            io.BytesIO(b"rate limit"),
        )

    monkeypatch.setattr(server.urllib.request, "urlopen", fake_urlopen)
    status, text, retry_after = server.call_model("hello")
    assert status == 429
    assert text == ""
    assert retry_after == "4"
