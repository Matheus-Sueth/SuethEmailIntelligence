from app.modules.imports.schemas import parse_eml, parse_json


def test_parse_eml_normalizes_headers_and_body() -> None:
    raw = (
        b"From: Alice Example <ALICE@example.com>\r\n"
        b"To: Bob <bob@example.com>\r\n"
        b"Subject: Quarterly update\r\n"
        b"Date: Tue, 15 Dec 2026 10:00:00 -0300\r\n"
        b"Message-ID: <abc@example.com>\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\nHello there"
    )
    parsed = parse_eml(raw)
    assert parsed["sender"] == "alice@example.com"
    assert parsed["recipients_json"] == ["bob@example.com"]
    assert parsed["subject"] == "Quarterly update"
    assert parsed["body_text"] == "Hello there"
    assert parsed["sent_at"].isoformat() == "2026-12-15T13:00:00+00:00"


def test_parse_json_accepts_single_or_multiple_messages() -> None:
    raw = b'{"from":"Alice <alice@example.com>","to":["bob@example.com"],"subject":"Hello","body":"Text"}'
    result = parse_json(raw)
    assert len(result) == 1
    assert result[0]["sender"] == "alice@example.com"
    assert result[0]["body_text"] == "Text"


def test_parse_json_rejects_invalid_payload() -> None:
    try:
        parse_json(b'{"email":')
    except ValueError as exc:
        assert "Invalid" in str(exc)
    else:
        raise AssertionError("Invalid JSON must be rejected")


def test_parse_eml_extracts_html_when_plain_text_is_missing() -> None:
    raw = (
        b"From: sender@example.com\r\n"
        b"Content-Type: text/html; charset=utf-8\r\n\r\n"
        b"<html><body><p>Hello</p><p>World</p></body></html>"
    )
    parsed = parse_eml(raw)
    assert parsed["body_text"] == "Hello\nWorld"


def test_parse_eml_rejects_unknown_charset() -> None:
    raw = (
        b"From: sender@example.com\r\n"
        b"Content-Type: text/plain; charset=x-unknown-charset\r\n\r\n"
        b"Hello"
    )
    try:
        parse_eml(raw)
    except ValueError as exc:
        assert "charset" in str(exc)
    else:
        raise AssertionError("Unknown MIME charset must be rejected")


def test_parse_eml_ignores_non_text_top_level_payload() -> None:
    raw = (
        b"From: sender@example.com\r\n"
        b"Subject: Attachment only\r\n"
        b"Content-Type: application/octet-stream\r\n"
        b"Content-Transfer-Encoding: base64\r\n\r\n"
        b"SGVsbG8="
    )
    parsed = parse_eml(raw)
    assert parsed["body_text"] == ""
    assert parsed["subject"] == "Attachment only"


def test_parse_json_extracts_conversation_id() -> None:
    raw = (
        b'{"from":"alice@example.com","subject":"Follow-up",'
        b'"body":"Second message","conversation_id":"outlook-thread-123"}'
    )
    parsed = parse_json(raw)
    assert parsed[0]["source_conversation_id"] == "outlook-thread-123"


def test_parse_eml_extracts_supported_conversation_header() -> None:
    raw = (
        b"From: alice@example.com\r\n"
        b"X-MS-Exchange-Organization-ConversationId: outlook-thread-456\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
        b"Follow-up"
    )
    parsed = parse_eml(raw)
    assert parsed["source_conversation_id"] == "outlook-thread-456"


def test_parse_eml_without_conversation_header_remains_unthreaded() -> None:
    raw = (
        b"From: alice@example.com\r\n"
        b"Subject: Independent email\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
        b"Hello"
    )
    parsed = parse_eml(raw)
    assert parsed["source_conversation_id"] is None


def test_parse_json_rejects_oversized_conversation_identifier() -> None:
    raw = (
        b'{"from":"alice@example.com","subject":"Follow-up","body":"Text",'
        + b'"conversation_id":"' + (b"x" * 513) + b'"}'
    )
    try:
        parse_json(raw)
    except ValueError as exc:
        assert "512 characters" in str(exc)
    else:
        raise AssertionError("Oversized conversation identifiers must be rejected")
