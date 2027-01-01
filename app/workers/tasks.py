from datetime import UTC, datetime

from app.core.redis import get_redis


def heartbeat() -> dict[str, str]:
    """Simple infrastructure smoke task; never accesses email content."""
    timestamp = datetime.now(UTC).isoformat()
    get_redis().set("service:worker:heartbeat", timestamp, ex=300)
    return {"status": "ok", "timestamp": timestamp}


from sqlmodel import Session

from app.core.database import engine
from app.modules.analysis.service import analyze_email


def analyze_email_task(email_id: str) -> dict[str, str | bool | None]:
    """Analyze one imported email locally; never log or return its raw content."""
    with Session(engine) as session:
        return analyze_email(session, email_id)
