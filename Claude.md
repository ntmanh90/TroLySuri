# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> This file (`Claude.md`) covers **only** how to run, build, and navigate the code — no business logic. Product/domain rules live in:
> - **[`docs/domain.md`](docs/domain.md)** — current business logic: sessions, the learn-then-reward flow, child/subject keys, quiz thresholds, entertainment gating, progress semantics, CSV filtering. Read this before changing any rule about who-can-watch-what or how progress advances.
> - **[`docs/spec-mvp.md`](docs/spec-mvp.md)** — the original MVP product spec (historical reference). The codebase has grown past it into a structured *learn-then-reward* app for two specific children, not just a voice Q&A toy.

## Run / build

There is no test suite or linter. Develop by running the two servers.

- **Everything at once (Windows):** `suri-web/start.bat` — creates the backend venv, installs both dependency sets, launches backend on `:8000` and frontend on `:3000`, opens the browser.
- **Backend only:** from `suri-web/backend`, activate `venv`, then `uvicorn app.main:app --reload --port 8000`. Deps: `pip install -r requirements.txt`.
- **Frontend only:** from `suri-web/frontend`, `npm run dev` (Vite dev server on `:3000`). Build with `npm run build`, preview with `npm run preview`.
- The Vite dev server proxies `/api/*` → `http://localhost:8000` (see `vite.config.js`), so the frontend calls relative `/api` paths with no base URL. CORS on the backend only allows `localhost:3000`.

**Hard dependency:** the backend shells out to the `claude` CLI (`subprocess.run(["claude", "-p", prompt, "--model", "claude-haiku-4-5-20251001"])`) for both the voice brain and quiz generation. The `claude` binary must be on PATH or those endpoints return error JSON. There is no Anthropic API key / SDK — all LLM calls go through the CLI.

## Architecture

**Backend (FastAPI, `suri-web/backend/app`)** — all routes live in `main.py`; logic is split into single-responsibility modules under `services/`, each a stateless module of functions (no classes, imported as `import ... as ss/ps/vs/...`). What each module is responsible for:

- `claude_client.py` — voice brain. Shells the transcript to the `claude` CLI, regex-extracts the first `{...}` JSON block from stdout, returns `{type: answer|youtube|error, ...}`. All failures degrade to an `error`-type dict (never raises).
- `youtube_service.py` — `search_youtube(query)` via `youtube-search-python`, returns first `videoId` or `None`.
- `csv_loader.py` — lesson/entertainment CSV store, **loaded once at startup** (`lifespan` → `load_all()`) into in-memory dicts keyed by `(child, subject)` / `(child, playlist)`. (Filtering rules: `docs/domain.md`.)
- `session_service.py` — time → session logic and per-child config (`CHILD_CONFIG`).
- `progress_service.py` — reads/writes the only persistent state, `backend/data/progress.json` (read-modify-write the whole file per mutation; `_ensure_today()` seeds today).
- `video_service.py` — turns a CSV topic row into a playable video dict (YouTube id/embed resolution).
- `quiz_service.py` — generates N multiple-choice questions for a topic via the `claude` CLI (expects a JSON array back).
- `entertainment_service.py` — reward content selection (per-child playlists + shared music).

The endpoints split into two flows: the **learning loop** (`/api/session/*`, `/api/topic/*`, `/api/lesson/*`, `/api/quiz/*`, `/api/entertainment/*`) and the separate, simpler **voice** path (`/api/suri/ask`). How these fit together — sessions, the learn-then-reward gate, progress advancement — is **business logic; see `docs/domain.md`.**

**Frontend (React 18 + Vite, `suri-web/frontend/src`)** — plain React, **no router** and no state library. `App.jsx` is a manual page switch (`home` / `learning` / `entertainment`) over `useState`, passing nav callbacks down. Pages live in `pages/`, reusable UI in `components/`, browser-API logic in `hooks/` (`useSpeechRecognition` for vi-VN STT via the Web Speech API, `useSpeechSynthesis` for TTS, `useSession`). All HTTP goes through two thin fetch wrappers: `api/learningApi.js` (learning/quiz/entertainment endpoints) and `api/suriApi.js` (the voice `/ask`). Styling is a single `App.css`.

## Conventions & gotchas

- **`child` / `subject` keys are fixed strings** with a second parallel set of keys used by progress; the exact values and their mappings are domain rules — see `docs/domain.md`. The code bridges them via `main._subject_to_key()` and `session_service.get_session_subject_key()`; touching one mapping means touching both.
- Vietnamese is used throughout — user-facing strings, log messages, and code comments. Match that. Source files and CSVs are UTF-8 (CSVs are UTF-8 **BOM**, read with `utf-8-sig`).
- CSV data lives in **two** places: the canonical copies the backend reads are `suri-web/backend/data/csv/`; the top-level `doc/` folder holds source data + the data spec. Edit the `backend/data/csv/` copies for runtime behavior.
- `progress.json` is real saved state, not a fixture — deleting it resets all children's progress for the day.
