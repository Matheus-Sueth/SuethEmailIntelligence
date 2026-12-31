# Foundation V0.6.0

This repository is public; sensitive business rules, architecture decisions and acceptance evidence are maintained in [Notion](https://app.notion.com/p/447c06b213568120bcfcd6943138837b?pvs=204).

Implemented in this branch: Python project, FastAPI liveness/readiness/dependency endpoints, simple bilingual status page, SQLModel model and first Alembic migration, Redis/RQ worker with JSON serialization, APScheduler heartbeat, six Compose services, optional NVIDIA GPU override, Docker health checks, tests and CI.

Not yet implemented: Outlook MCP, EML/JSON import, real email queues, user authentication, attachment processing, classifications, AI prompts, generated drafts, OpenAI, Teams MCP, client-facing dashboard or full bilingual UI.

## Known gaps

- Model weights must be downloaded explicitly into Ollama volume.
- CI does not exercise live MySQL/Redis/Ollama; Docker end-to-end acceptance must be run locally.
- No runtime performance measurements on the target computer.
- Python dependency ranges and Docker image tags require lock/digest pinning before a release intended for reproducible external deployments.
- Docker Compose deployment is localhost-oriented and not a public multiuser service.
