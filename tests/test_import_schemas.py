from app.modules.imports.schemas import parse_eml, parse_json


def test_parse_eml_normalizes_headers_and_body() -> None:
    raw = ("From: Alice Example <ALICE@example.com>\\r\\n"
           "To: Bob <bob@example.com>\\r\\n"
           "Subject: Quarterly update\\r\\n"
           "Date: Tue, 15 Dec 2026 10:00:00 -0300\\r\\n"
           "Message-ID: <abc@example.com>\\r\\n"
           "Content-Type: text/plain; charset=utf-8\\r\\n\\r\\nHello there").encode()
    parsed = parse_eml(raw)
    assert parsed["sender"] == "alice@example.com"
    assert parsed["recipients"] == ["bob@example.com"]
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
