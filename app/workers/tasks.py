from datetime import UTC, datetime

from app.core.redis import get_redis


def heartbeat() -> dict[str, str]:
    """Simple infrastructure smoke task; never accesses email content."""
    timestamp = datetime.now(UTC).isoformat()
    get_redis().set("service:worker:heartbeat", timestamp, ex=300)
    return {"status": "ok", "timestamp": timestamp}
