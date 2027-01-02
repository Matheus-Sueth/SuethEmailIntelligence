import json
from datetime import UTC, datetime
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses, parsedate_to_datetime
from hashlib import sha256
from html.parser import HTMLParser
from typing import Any


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        cleaned = data.strip()
        if cleaned:
            self.parts.append(cleaned)


def _html_to_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value)
    return "\n".join(parser.parts)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _addresses(value: str | list[str] | None) -> list[str]:
    if not value:
        return []
    raw = value if isinstance(value, list) else [value]
    return [address.lower() for _, address in getaddresses(raw) if address]


def _record(data: dict[str, Any], raw: bytes) -> dict[str, Any]:
    sender = data.get("from") or data.get("sender") or ""
    recipients = data.get("to") or data.get("recipients") or []
    body = data.get("text") or data.get("body") or ""
    if not body and data.get("html"):
        body = _html_to_text(str(data["html"]))
    if isinstance(body, list):
        body = "\n".join(str(item) for item in body)
    sender_addresses = _addresses(str(sender))
    source_conversation_id = str(
        data.get("conversation_id")
        or data.get("conversationId")
        or data.get("thread_id")
        or ""
    ).strip() or None
    if source_conversation_id and len(source_conversation_id) > 512:
        raise ValueError("Conversation identifier exceeds 512 characters")
    return {
        "message_id": str(data.get("message_id") or data.get("messageId") or "").strip() or None,
        "source_conversation_id": source_conversation_id,
        "subject": str(data.get("subject") or "").strip(),
        "sender": sender_addresses[0] if sender_addresses else "",
        "recipients_json": _addresses(recipients if isinstance(recipients, list) else str(recipients)),
        "sent_at": _parse_datetime(str(data.get("date") or data.get("sent_at") or "")),
        "body_text": str(body).strip(),
        "content_hash": sha256(raw).hexdigest(),
    }


def _get_part_text(part: Any) -> str:
    try:
        content = part.get_content()
    except (KeyError, LookupError, UnicodeDecodeError) as exc:
        raise ValueError("Unsupported or invalid MIME charset") from exc
    if not isinstance(content, str):
        raise TypeError("MIME body part is not text")
    return content


def parse_eml(raw: bytes) -> dict[str, Any]:
    try:
        message = BytesParser(policy=policy.default).parsebytes(raw)
    except (LookupError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError("Invalid EML message") from exc
    body = ""
    html_body = ""
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_disposition() == "attachment":
                continue
            if part.get_content_type() == "text/plain" and not body:
                body = _get_part_text(part)
            elif part.get_content_type() == "text/html" and not html_body:
                html_body = _get_part_text(part)
    elif message.get_content_type() == "text/html":
        html_body = _get_part_text(message)
    elif message.get_content_type() == "text/plain":
        body = _get_part_text(message)
    normalized = {
        "message_id": message.get("Message-ID"),
        "conversation_id": (
            message.get("X-MS-Exchange-Organization-ConversationId")
            or message.get("Conversation-ID")
            or message.get("Thread-ID")
        ),
        "subject": str(message.get("Subject") or ""),
        "from": str(message.get("From") or ""),
        "to": [str(value) for value in message.get_all("To", [])],
        "date": str(message.get("Date") or ""),
        "text": body or _html_to_text(html_body),
    }
    return _record(normalized, raw)


def parse_json(raw: bytes) -> list[dict[str, Any]]:
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid UTF-8 JSON file") from exc
    entries = payload if isinstance(payload, list) else [payload]
    if not entries or any(not isinstance(item, dict) for item in entries):
        raise ValueError("JSON must contain an object or a list of email objects")
    return [
        _record(item, json.dumps(item, ensure_ascii=False, sort_keys=True).encode())
        for item in entries
    ]
