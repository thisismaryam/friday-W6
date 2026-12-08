# FRIDAY's Kitchen

## Project Overview

This folder contains the starter backend, frontend bridge, offline tests, and setup files for connecting your Week 5 frontend to a FastAPI server in Week 6:

* **`server/server.py`**: The FastAPI backend ("the kitchen"), with `TODO` comments pointing to the Week 6 instructional deck for each step.
* **`web/server-reply.js`**: Connects your Week 5 frontend to the backend server instead of `fakeReply` (`TODO 8` implements the `fetch` call).
* **`tests/test_server.py`**: Unit tests using a mock model so they run offline without hitting the network. Each failing test maps to a `TODO`.
* **`requirements.txt`**: Dependencies pinned to exact `name==version` entries.
* **`.github/workflows/tests.yml`**: GitHub Actions workflow that runs the test suite offline.

## Setup & Files to Add

Copy your Week 5 files into place: bring over your `web/` folder (keeping this `web/server-reply.js`) and `tests/test_page.py`. Then update your frontend:

1. In `web/index.html`, load `server-reply.js` before `app.js`:
```html
<script src="server-reply.js" defer></script>

```


2. In `web/app.js`, replace `fakeReply(text)` with `serverReply(text)`.

Also add your own `PLAN.md` (Part 4), `server/diagram.png`, and your code word in `.converge`.

## Installation

Create a virtual environment once, activate it, and install the pinned dependencies.

Using `uv` (as in Week 3):

```bash
uv venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
uv pip install -r requirements.txt

```

Using standard `pip`:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

```

If you add packages, freeze them so every entry stays pinned as `name==version`:

```bash
uv pip freeze > requirements.txt     # Without uv: pip freeze > requirements.txt

```

Keep `requirements.txt` lean—our checker reads at most 40 lines, and GitHub installs only this file. That is why this starter lists `fastapi` and `uvicorn` directly instead of `fastapi[standard]`, which pulls in many extra packages.

## Configure Model Credentials

Choose the free model from Week 2 or pick one from the course's **Free options** page, then set these environment variables in the terminal running the server (they stay active until you close that terminal session).

Note the name changes from Season 1 (Weeks 2–4): what used to be `FRIDAY_API_KEY` is now `MODEL_API_KEY`, and `MODEL_BASE_URL` uses the same provider URL without `/chat/completions` at the end.

```bash
export MODEL_API_KEY="paste-your-key-here"
export MODEL_BASE_URL="the provider's address from the free options page"
export FRIDAY_MODEL="a model name your provider lists"

```

On Windows PowerShell:

```powershell
$env:MODEL_API_KEY = "paste-your-key-here"
$env:MODEL_BASE_URL = "the provider's address from the free options page"
$env:FRIDAY_MODEL = "a model name your provider lists"

```

If you are running Ollama locally, omit `MODEL_API_KEY` and `MODEL_BASE_URL` (Ollama's default base URL is used automatically) and set only `FRIDAY_MODEL`.

## Running the App

Open two terminals in the project root folder:

```bash
# Terminal 1: FastAPI server on port 8000
python -m uvicorn server.server:app --reload

# Terminal 2: Frontend server on port 5500
cd web && python -m http.server 5500

```

> **Why `uvicorn` instead of `fastapi dev`?** `fastapi dev server/server.py` requires `fastapi[standard]`. Because this starter installs `fastapi` without extras, running `fastapi dev` prints a message asking you to install `fastapi[standard]`. Use `python -m uvicorn` instead.

Once running:

* Open `http://localhost:5500` and click **Send** to test the UI.
* Open `http://localhost:8000/docs` to test individual API routes interactively.

## Running Tests

Run the test suite from the project root using `python -m pytest` (rather than plain `pytest`) so tests can reliably import `server/server.py`:

```bash
python -m pytest

```

## What's Next

In **Week 7**, FRIDAY gains memory—moving tasks and chat history into a database so restarts no longer wipe your data.