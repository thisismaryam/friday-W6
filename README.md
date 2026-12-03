# FRIDAY's kitchen

## Project Overview

- `server/server.py`: The FastAPI backend server, containing TODOs referencing the corresponding Week 6 instructional deck.
- `web/server-reply.js`: Connects the Week 5 frontend to the backend server instead of using `fakeReply` (TODO 8 implements the `fetch` request).
- `tests/test_server.py`: Server unit tests using a mock model so tests run offline. Each failing test identifies its corresponding TODO.
- `requirements.txt`: Project dependencies pinned to exact versions.
- `.github/workflows/tests.yml`: GitHub Actions workflow that runs the test suite offline.

## What is in this folder

- `server/server.py`: the kitchen (FastAPI), with TODOs that name the Week 6 deck teaching each step.
- `web/server-reply.js`: lets your Week 5 page ask your server instead of `fakeReply`. TODO 8 is the `fetch`.
- `tests/test_server.py`: tests with a fake model, so they never touch the network. Each red test names its TODO.
- `requirements.txt`: every package pinned to an exact version.
- `.github/workflows/tests.yml`: runs the tests on GitHub, with the network switched off.

**Copy in your Week 5 page:** your whole `web/` folder (keep this `web/server-reply.js`) and your `tests/test_page.py`. Then:

1. In `web/index.html`, load the new file before `app.js`: `<script src="server-reply.js" defer></script>`
2. In `web/app.js`, change `fakeReply(text)` to `serverReply(text)`.

Add your own `PLAN.md` (Part 4), `server/diagram.png`, and your code word in `.converge`.

## Install

Make the project's virtual environment once, switch it on, and install the pinned packages. With uv, as in Week 3:

```
uv venv
source .venv/bin/activate          (Windows PowerShell: .venv\Scripts\Activate.ps1)
uv pip install -r requirements.txt
```

Without uv: `python -m venv .venv`, switch it on the same way, then `python -m pip install -r requirements.txt`.

Added a package? Install it, then `uv pip freeze > requirements.txt` (without uv: `pip freeze > requirements.txt`), so every line stays `name==version`. GitHub and our checker install only this file, and our checker takes at most 40 lines. That's why this starter installs `fastapi` and `uvicorn` on their own, not `fastapi[standard]`, whose list is longer.

## Give the kitchen its key

Use the free model you set up in Week 2 (or pick one from the course's **Free options** page), then set three settings in the terminal that runs the server. They last until you close that window. Season 1 (Weeks 2 to 4) called the key `FRIDAY_API_KEY` and the whole address `FRIDAY_URL`; the server reads `MODEL_API_KEY`, and `MODEL_BASE_URL` is the same address without `/chat/completions` on the end.

```
export MODEL_API_KEY="paste-your-key-here"
export MODEL_BASE_URL="the provider's address from the free options page"
export FRIDAY_MODEL="a model name your provider lists"
```

On Windows PowerShell: `$env:MODEL_API_KEY = "paste-your-key-here"`, and the same for the other two. With Ollama on your own computer, leave out the key and the address (Ollama's is the default) and set only `FRIDAY_MODEL`.

## Start it

Two terminals, both in this top folder:

```
python -m uvicorn server.server:app --reload       the kitchen, on door 8000
cd web && python -m http.server 5500               the page, on door 5500
```

`fastapi dev server/server.py` works only if you install `fastapi[standard]`. This starter installs FastAPI without its command, so `fastapi dev` prints *To use the fastapi command, please install "fastapi[standard]"*: use the `python -m uvicorn` line above.

Open `http://localhost:5500` and press Send. Open `http://localhost:8000/docs` to try each route by hand.

## Run the tests

```
python -m pytest
```

Use `python -m pytest`, not plain `pytest`, from this top folder: it lets the tests import `server/server.py`.

## Next

Week 7: FRIDAY remembers. Tasks and chats move into a database, so a restart no longer wipes them.
