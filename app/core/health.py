import httpx
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.core.database import engine
from app.core.redis import get_redis


def check_dependencies() -> dict[str, str]:
    statuses: dict[str, str] = {}
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        statuses["mysql"] = "ok"
    except SQLAlchemyError:
        statuses["mysql"] = "unavailable"

    try:
        statuses["redis"] = "ok" if get_redis().ping() else "unavailable"
    except RedisError:
        statuses["redis"] = "unavailable"

    try:
        response = httpx.get(f"{get_settings().ollama_url.rstrip('/')}/api/tags", timeout=3)
        response.raise_for_status()
        models = response.json().get("models", [])
        target = get_settings().ollama_model
        statuses["ollama"] = "ok"
        statuses["ollama_model"] = (
            "available" if any(
                str(model.get("name", "")) == target or
                str(model.get("model", "")) == target
                for model in models
            ) else "not_downloaded"
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        statuses["ollama"] = "unavailable"
        statuses["ollama_model"] = "unknown"

    return statuses
