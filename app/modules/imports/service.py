import logging

from redis.exceptions import RedisError
from rq.exceptions import DuplicateJobError
from sqlmodel import Session, select

from app.config import get_settings
from app.modules.analysis.queue import enqueue_conversation_analysis, enqueue_email_analysis
from app.modules.imports.schemas import parse_eml, parse_json
from app.modules.processing.models import EmailConversation, EmailRecord, utc_now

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
    conversation_triggers: dict[str, str] = {}
    for item in records:
        existing = session.exec(
            select(EmailRecord.id).where(EmailRecord.content_hash == item["content_hash"])
        ).first()
        if existing:
            duplicates += 1
            continue

        source_conversation_id = item.pop("source_conversation_id", None)
        conversation = None
        conversation_id = None
        if source_conversation_id:
            conversation = session.exec(
                select(EmailConversation).where(
                    EmailConversation.source_conversation_id == source_conversation_id
                )
            ).first()
            if conversation is None:
                conversation = EmailConversation(source_conversation_id=source_conversation_id)
                session.add(conversation)
                session.flush()
            conversation_id = conversation.id

        if conversation is not None:
            conversation.updated_at = utc_now()
            session.add(conversation)
        email = EmailRecord(**item, conversation_id=conversation_id)
        session.add(email)
        session.flush()
        imported_ids.append(email.id)
        if conversation_id:
            conversation_triggers[conversation_id] = email.id
        imported += 1

    session.commit()
    if get_settings().email_analysis_auto_enqueue:
        for email_id in imported_ids:
            try:
                enqueue_email_analysis(email_id)
            except (RedisError, DuplicateJobError):
                logger.warning("Unable to enqueue email analysis; record remains pending")
        for conversation_id, trigger_email_id in conversation_triggers.items():
            try:
                enqueue_conversation_analysis(conversation_id, trigger_email_id)
            except (RedisError, DuplicateJobError):
                logger.warning("Unable to enqueue conversation analysis; conversation remains saved")
    return {"imported": imported, "duplicates": duplicates, "rejected": 0}
