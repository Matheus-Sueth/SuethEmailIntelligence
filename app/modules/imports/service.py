from sqlmodel import Session, select

from app.modules.imports.schemas import parse_eml, parse_json
from app.modules.processing.models import EmailRecord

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
    for item in records:
        existing = session.exec(
            select(EmailRecord.id).where(EmailRecord.content_hash == item["content_hash"])
        ).first()
        if existing:
            duplicates += 1
            continue
        session.add(EmailRecord(**item))
        imported += 1
    session.commit()
    return {"imported": imported, "duplicates": duplicates, "rejected": 0}
