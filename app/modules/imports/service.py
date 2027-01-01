import logging

from redis.exceptions import RedisError
from rq.exceptions import DuplicateJobError
from sqlmodel import Session, select

from app.config import get_settings
from app.modules.analysis.queue import enqueue_email_analysis
from app.modules.imports.schemas import parse_eml, parse_json
from app.modules.processing.models import EmailRecord

logger = logging.getLogger(__name__)

MAX_IMPORT_BYTES = 10 * 1024 * 1024
MAX_EMAILS_PER_FILE = 1000


def import_content(session: Session, filename: str, content: bytes) -> dict[str, int]:
    if not content:
        raise ValueError("The uploaded file is empty")
    if len(content) > MAX_IMPORT_BYTES:
        raise ValueError("File exceeds the 10 MiB import limit")
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix == "eml":
        records = [parse_eml(content)]
    elif suffix == "json":
        records = parse_json(content)
    else:
        raise ValueError("Unsupported file type; use .eml or .json")
    if len(records) > MAX_EMAILS_PER_FILE:
        raise ValueError("A JSON file may contain at most 1000 emails")

    imported = duplicates = 0
    imported_ids: list[str] = []
    for item in records:
        existing = session.exec(
            select(EmailRecord.id).where(EmailRecord.content_hash == item["content_hash"])
        ).first()
        if existing:
            duplicates += 1
            continue
        email = EmailRecord(**item)
        session.add(email)
        imported_ids.append(email.id)
        imported += 1
    session.commit()
    if get_settings().email_analysis_auto_enqueue:
        for email_id in imported_ids:
            try:
                enqueue_email_analysis(email_id)
            except (RedisError, DuplicateJobError):
                logger.warning("Unable to enqueue email analysis; record remains pending")
    return {"imported": imported, "duplicates": duplicates, "rejected": 0}
