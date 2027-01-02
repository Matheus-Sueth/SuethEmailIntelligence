from datetime import UTC, datetime

from sqlmodel import Session

from app.core.database import engine
from app.core.redis import get_redis
from app.modules.analysis.conversation_service import analyze_conversation
from app.modules.analysis.service import analyze_email


def heartbeat() -> dict[str, str]:
    """Simple infrastructure smoke task; never accesses email content."""
    timestamp = datetime.now(UTC).isoformat()
    get_redis().set("service:worker:heartbeat", timestamp, ex=300)
    return {"status": "ok", "timestamp": timestamp}


def analyze_email_task(email_id: str) -> dict[str, str | bool | None]:
    """Analyze one imported email locally; never log or return its raw content."""
    with Session(engine) as session:
        return analyze_email(session, email_id)



def analyze_conversation_task(conversation_id: str) -> dict[str, object]:
    """Summarize a conversation locally without logging message content."""
    with Session(engine) as session:
        return analyze_conversation(session, conversation_id)
