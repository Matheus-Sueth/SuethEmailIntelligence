# Sueth Email Intelligence

[Português](README.pt-BR.md) · [Documentation hub (Notion)](https://app.notion.com/p/447c06b213568120bcfcd6943138837b?pvs=204)

Local-first, single-user email intelligence. V0.7.0 adds local email analysis and a bilingual dashboard. V0.8.0 is under development with conversation grouping, consolidated summaries, and configurable classification dimensions. Functional validation with real professional emails is scheduled for V1.0.0. Import accepts raw file bytes via `POST /api/v1/imports?filename=mail.eml` (or `.json`).

## Architecture

Python 3.12 · FastAPI · SQLModel · Alembic · MySQL · Redis/RQ · APScheduler · Ollama · Docker Compose. The web app, worker and scheduler share one Python package and run as separate processes. The default environment uses CPU for Ollama. The app has basic server-rendered HTML; Bootstrap, HTMX, Chart.js and SweetAlert2 are reserved for the dashboard delivery.

## Requirements

Docker Engine with Compose v2, available memory for a local Ollama model, and an internet connection for the initial image/model downloads. Docker Desktop + WSL2 is supported in principle but has not been validated on the target PC.

## Getting started

1. Copy `.env.example` to `.env` and set strong unique values for `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD`.
2. Run `docker compose up --build -d`.
3. Run `docker compose exec ollama ollama pull qwen2.5-coder:3b`. This downloads model weights; it is not done automatically.
4. Open http://127.0.0.1:8000. Check `/health/live`, `/health/ready`, and `/health/dependencies`.
5. Run `docker compose logs -f app worker scheduler` to inspect logs (do not share logs containing private data).

`/health/ready` requires MySQL and Redis; the Ollama status is checked separately so the app can start before the model is downloaded. Only the app is published on localhost. MySQL, Redis and Ollama are internal.

Optional NVIDIA GPU support: review `compose.gpu.yaml` and Docker GPU prerequisites, then use `docker compose -f compose.yaml -f compose.gpu.yaml up --build -d`. See the official Ollama Docker instructions.

## Local development / tests

```sh
python -m pip install -e ".[dev]"
ruff check .
python -m compileall -q app migrations tests
pytest -q
```

The continuous integration checks Python code and Compose configuration; it does not pull a multi-GB model or execute a Docker end-to-end test. Before accepting V0.6.0, test the actual six-container deployment.

## Documentation and security

Notion is the **source of truth** for requirements, architecture, roadmap, decisions, and acceptance evidence. The public repository contains no customer emails, tokens, database dumps, or real fixtures. `.env` is not committed. Outlook MCP is being investigated separately. OpenAI and automatic email drafts are not part of the MVP.

MIT licensed. No cloud inference is wired into this foundation.
