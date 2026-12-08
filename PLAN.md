# FRIDAY's Kitchen — Implementation Plan

## Part 1: What the Kitchen Promises

FRIDAY's chat page (`web/` on `http://localhost:5500`) never talks to the AI model directly and never sees any API key. Instead, all browser requests go through FRIDAY's FastAPI server (`server/server.py` on `http://localhost:8000`):

- **Secret isolation**: `MODEL_API_KEY`, `MODEL_BASE_URL`, and `FRIDAY_MODEL` live only in server environment variables. Nothing in `web/` contains an API key or model provider URL.
- **CORS boundary**: Only the local frontend origin (`http://localhost:5500`) is allowed to call the API.
- **Fail-safe behavior**: Untrusted input gets a clean `422` before touching the model; transient model failures (`429`, `5xx`, timeouts) are retried with bounded exponential backoff; permanent failures or exhausted budgets return a friendly `503`.

## Part 2: Architecture & Message Flow

See [`server/diagram.png`](server/diagram.png) for the system diagram showing the three boxes (`localhost:5500` browser page, `localhost:8000` FastAPI server, and external model provider):

1. **Happy path**: User clicks **Send** -> browser `fetch("http://localhost:8000/chat")` -> FastAPI validates input with Pydantic -> server calls `MODEL_BASE_URL/chat/completions` with `Authorization: Bearer $MODEL_API_KEY` and a 10s timeout -> model returns `200` -> server returns `{"reply": "..."}` -> page streams the words onto the screen.
2. **Unhappy path (429 / 5xx / timeout)**: Model returns `429` (or `5xx` / timeout) -> server waits with exponential backoff + jitter (or `Retry-After`) within the 20s budget and retries -> if the model still fails or budget expires, server returns `503` -> page shows `"FRIDAY's busy. Try again in a minute."`.

## Part 3: Validation, Timeouts & Retry Policy

- **Input validation (`ChatIn`)**: `message` must be a string with `min_length=1` and `max_length=2000`. Empty strings, missing `message`, wrong types, or `2001+` character strings automatically return `422`.
- **Timeout**: Every outbound model HTTP request sets `timeout=10` seconds (`TIMEOUT = 10`) so a hanging model cannot stall the server.
- **Retry policy**:
  - Retry only transient failures: `429`, `5xx` (`500–599`), and network/timeout errors (`504`).
  - Never retry client/auth errors (`400`, `401`, `403`, `404`, etc.) — fail immediately.
  - Wait `Retry-After` if provided as a valid number; otherwise `min(30, 2 ** attempt) + random.uniform(0, 1)`.
  - Stop retrying once total wait or elapsed time would exceed `BUDGET = 20` seconds (or max attempts), then return `503`.

## Part 4: Menu of Routes

| Method | Path | Purpose | Request Body | Responses |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Health check to verify the kitchen server is up | None | `200 OK`: `{"ok": true}` |
| `POST` | `/chat` | Validate a user message, ask the model with retries, and return the reply | `{"message": "<1..2000 chars>"}` | `200 OK`: `{"reply": "<text>"}`<br>`422 Unprocessable Entity`: validation error (empty, missing, or >2,000 chars)<br>`503 Service Unavailable`: `{"detail": "FRIDAY's busy. Try again in a minute."}` when the model fails or retries time out |

### Route Decided Not to Build

- **`GET /history`**: We intentionally left conversation history out of Week 6. FRIDAY does not have a database yet (persistence is planned for Week 7), so keeping the server stateless avoids storing unauthenticated messages in memory and keeps the API contract small and predictable.

## Part 5: Verification & Offline Tests

- All tests live in [`tests/test_server.py`](tests/test_server.py) and run offline using `python -m pytest` (no live network calls; `ask_model`, `call_model`, and `urllib.request.urlopen` are monkeypatched with fakes, and `time.sleep` is replaced by a fake clock).
- GitHub Actions (`.github/workflows/tests.yml`) runs secret history scanning and executes `python -m pytest` with networking disabled (`sudo unshare --net`).
