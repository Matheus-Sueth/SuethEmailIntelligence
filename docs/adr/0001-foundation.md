# ADR-0001: Single-codebase six-container foundation

Status: Accepted baseline for implementation planning (V0.6.0). Date: 2026-12-31.

Decision: Python, FastAPI, Jinja2, SQLModel with Alembic, MySQL as source of truth, Redis plus RQ for work queues, APScheduler for periodic tasks, Ollama as local inference server, Docker Compose services app/worker/scheduler/database/redis/ollama. CPU default, GPU optional. MIT license and public GitHub from the beginning. Code English, UI/docs bilingual; Bootstrap, HTMX, Chart.js and SweetAlert2 for forthcoming UI.

Consequences: background work cannot block HTTP requests; Redis is not the authoritative record for business status; jobs must be idempotent and recoverable from MySQL in subsequent deliveries. Outlook MCP remains a separate feasibility investigation. Six containers introduce startup dependencies and RAM usage; validate on target hardware.

Current implementation uses only a maintenance heartbeat, not email processing. Architectural source of truth: [Notion](https://app.notion.com/p/447c06b213568120bcfcd6943138837b?pvs=204).
